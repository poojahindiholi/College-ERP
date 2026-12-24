from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import UserManager
from django.dispatch import receiver
from django.db.models.signals import post_save
from django.db import models
from django.contrib.auth.models import AbstractUser
from datetime import datetime,timedelta




class CustomUserManager(UserManager):
    def _create_user(self, email, password, **extra_fields):
        email = self.normalize_email(email)
        user = CustomUser(email=email, **extra_fields)
        user.password = make_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        assert extra_fields["is_staff"]
        assert extra_fields["is_superuser"]
        return self._create_user(email, password, **extra_fields)


class Session(models.Model):
    start_year = models.DateField()
    end_year = models.DateField()

    def __str__(self):
        return "From " + str(self.start_year) + " to " + str(self.end_year)


class CustomUser(AbstractUser):
    USER_TYPE = ((1, "HOD"), (2, "Staff"), (3, "Student"))
    GENDER = [("M", "Male"), ("F", "Female")]
    
    
    username = None  # Removed username, using email instead
    email = models.EmailField(unique=True)
    user_type = models.CharField(default=1, choices=USER_TYPE, max_length=1)
    gender = models.CharField(max_length=1, choices=GENDER)
    profile_pic = models.ImageField()
    address = models.TextField()
    phone = models.CharField(max_length=15, blank=True, null=True)
    department = models.CharField(max_length=10, blank=True, null=True)
    fcm_token = models.TextField(default="")  # For firebase notifications
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = CustomUserManager()

    def __str__(self):
        return self.first_name + " " + self.last_name


class Course(models.Model):
    name = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Admin(models.Model):
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    admin_code = models.CharField(max_length=20, unique=True, null=True, blank=True)
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name='admins')
    is_super_admin = models.BooleanField(default=False, help_text="Super admins can access all courses and data")

    def __str__(self):
        return f"{self.admin.first_name} {self.admin.last_name} - {self.course.name if self.course else 'No Course'}"


class Book(models.Model):
    name = models.CharField(max_length=200)
    author = models.CharField(max_length=200)
    isbn = models.PositiveIntegerField()
    category = models.CharField(max_length=50)
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    subject = models.ForeignKey('Subject', on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)

    def __str__(self):
        return str(self.name) + " ["+str(self.isbn)+']'

    def is_available(self):
        return self.available_copies > 0


class Student(models.Model):
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.DO_NOTHING, null=True, blank=False)
    session = models.ForeignKey(Session, on_delete=models.DO_NOTHING, null=True)
    semester = models.PositiveIntegerField(null=True, blank=True)
    usn = models.CharField(max_length=20, unique=True, null=True, blank=True)
    subjects = models.ManyToManyField('Subject', related_name='enrolled_students', blank=True)

    def __str__(self):
        return self.admin.last_name + ", " + self.admin.first_name

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        # Enforce that all enrolled subjects belong to the student's course
        if self.course_id:
            invalid_subjects = self.subjects.exclude(course=self.course)
            if invalid_subjects.exists():
                invalid_names = ", ".join([s.name for s in invalid_subjects])
                raise ValidationError(
                    f"Student cannot be enrolled in subjects from other courses. "
                    f"Invalid subjects: {invalid_names}. All subjects must belong to {self.course.name}."
                )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class Library(models.Model):
    student = models.ForeignKey(Student,  on_delete=models.CASCADE, null=True, blank=False)
    book = models.ForeignKey(Book,  on_delete=models.CASCADE, null=True, blank=False)
    
    def __str__(self):
        return str(self.student)


def expiry():
    return datetime.today() + timedelta(days=14)


class IssuedBook(models.Model):
    STATUS_CHOICES = [
        ('Issued', 'Issued'),
        ('Returned', 'Returned'),
    ]
    
    book = models.ForeignKey(Book, on_delete=models.CASCADE, null=True, blank=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, null=True, blank=True)
    staff = models.ForeignKey('Staff', on_delete=models.CASCADE, null=True, blank=True)
    isbn = models.CharField(max_length=13, blank=True)
    issued_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField(default=expiry)
    returned_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Issued')

    class Meta:
        ordering = ['-issued_date']

    def __str__(self):
        borrower = self.student or self.staff
        return f"{self.book.name if self.book else 'Unknown'} - {borrower}"
    
    def fine(self):
        if self.status == 'Returned' and self.returned_date:
            days = (self.returned_date - self.issued_date).days
        else:
            days = (datetime.today().date() - self.issued_date).days
        if days > 14:
            return (days - 14) * 5
        return 0
    
    def borrower_name(self):
        if self.student:
            return f"{self.student.admin.first_name} {self.student.admin.last_name} (Student)"
        elif self.staff:
            return f"{self.staff.admin.first_name} {self.staff.admin.last_name} (Staff)"
        return "Unknown"


class Staff(models.Model):
    course = models.ForeignKey(Course, on_delete=models.DO_NOTHING, null=True, blank=False)
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    designation = models.CharField(max_length=50, blank=True, null=True)
    employee_id = models.CharField(max_length=20, unique=True, null=True, blank=True)

    def __str__(self):
        return self.admin.first_name + " " +  self.admin.last_name


class Subject(models.Model):
    name = models.CharField(max_length=120)
    staff = models.ForeignKey(Staff,on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        # Enforce that assigned staff belongs to the same course as the subject
        if self.staff_id and self.course_id and self.staff.course != self.course:
            raise ValidationError(
                f"Staff '{self.staff.admin.first_name} {self.staff.admin.last_name}' belongs to "
                f"course '{self.staff.course.name}', but subject is assigned to course '{self.course.name}'. "
                f"Staff must belong to the same course as the subject."
            )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class Attendance(models.Model):
    session = models.ForeignKey(Session, on_delete=models.DO_NOTHING)
    subject = models.ForeignKey(Subject, on_delete=models.DO_NOTHING)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class AttendanceReport(models.Model):
    student = models.ForeignKey(Student, on_delete=models.DO_NOTHING)
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE)
    status = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class LeaveReportStudent(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    date = models.CharField(max_length=60)
    message = models.TextField()
    status = models.SmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class LeaveReportStaff(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    date = models.CharField(max_length=60)
    message = models.TextField()
    status = models.SmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class FeedbackStudent(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    feedback = models.TextField()
    reply = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class FeedbackStaff(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    feedback = models.TextField()
    reply = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class NotificationStaff(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class NotificationStudent(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class StudentResult(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    test = models.FloatField(default=0)
    exam = models.FloatField(default=0)
    grade = models.CharField(max_length=5, blank=True)
    sgpa = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Exam(models.Model):
    name = models.CharField(max_length=200)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    session = models.ForeignKey(Session, on_delete=models.CASCADE)
    date = models.DateField()
    time = models.TimeField()
    duration = models.DurationField()
    room = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.name} - {self.subject} ({self.date})"


class HallTicket(models.Model):
    ticket_no = models.CharField(max_length=50, unique=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.ticket_no} - {self.student}"


class Mark(models.Model):
    EXAM_TYPE_CHOICES = [
        ('Internal', 'Internal'),
        ('External', 'External'),
        ('Assignment', 'Assignment'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='marks')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='marks')
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPE_CHOICES)
    marks_obtained = models.DecimalField(max_digits=5, decimal_places=2)
    max_marks = models.DecimalField(max_digits=5, decimal_places=2, default=100.00)
    semester = models.PositiveIntegerField(null=True, blank=True)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, null=True, blank=True)
    entered_by = models.ForeignKey(Staff, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['student', 'subject', 'exam_type', 'semester']

    def __str__(self):
        return f"{self.student.admin.first_name} {self.student.admin.last_name} - {self.subject.name} ({self.exam_type})"

    def percentage(self):
        if self.max_marks and self.max_marks > 0:
            return round((float(self.marks_obtained) / float(self.max_marks)) * 100, 2)
        return 0.0

    def grade(self):
        pct = self.percentage()
        if pct >= 90:
            return 'A+'
        elif pct >= 80:
            return 'A'
        elif pct >= 70:
            return 'B'
        elif pct >= 60:
            return 'C'
        elif pct >= 50:
            return 'D'
        elif pct >= 40:
            return 'E'
        else:
            return 'F'

    def grade_point(self):
        pct = self.percentage()
        if pct >= 90:
            return 10.0
        elif pct >= 80:
            return 9.0
        elif pct >= 70:
            return 8.0
        elif pct >= 60:
            return 7.0
        elif pct >= 50:
            return 6.0
        elif pct >= 40:
            return 5.0
        else:
            return 0.0

    def is_pass(self):
        return self.percentage() >= 40

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.marks_obtained is not None and self.max_marks is not None:
            if float(self.marks_obtained) > float(self.max_marks):
                raise ValidationError('Marks obtained cannot exceed maximum marks.')
        if self.marks_obtained is None:
            raise ValidationError('Marks obtained is required.')
        if self.max_marks is None or float(self.max_marks) <= 0:
            raise ValidationError('Max marks must be greater than zero.')


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('ADD_STUDENT', 'Add Student'),
        ('UPDATE_STUDENT', 'Update Student'),
        ('DELETE_STUDENT', 'Delete Student'),
        ('ADD_STAFF', 'Add Staff'),
        ('UPDATE_STAFF', 'Update Staff'),
        ('DELETE_STAFF', 'Delete Staff'),
        ('ADD_COURSE', 'Add Course'),
        ('UPDATE_COURSE', 'Update Course'),
        ('DELETE_COURSE', 'Delete Course'),
        ('ADD_SUBJECT', 'Add Subject'),
        ('UPDATE_SUBJECT', 'Update Subject'),
        ('DELETE_SUBJECT', 'Delete Subject'),
        ('ADD_SESSION', 'Add Session'),
        ('UPDATE_SESSION', 'Update Session'),
        ('DELETE_SESSION', 'Delete Session'),
        ('ADD_MARKS', 'Add Marks'),
        ('UPDATE_MARKS', 'Update Marks'),
        ('DELETE_MARKS', 'Delete Marks'),
        ('ADD_ATTENDANCE', 'Add Attendance'),
        ('UPDATE_ATTENDANCE', 'Update Attendance'),
        ('ADD_BOOK', 'Add Book'),
        ('UPDATE_BOOK', 'Update Book'),
        ('DELETE_BOOK', 'Delete Book'),
        ('ISSUE_BOOK', 'Issue Book'),
        ('RETURN_BOOK', 'Return Book'),
        ('ADD_EXAM', 'Add Exam'),
        ('UPDATE_EXAM', 'Update Exam'),
        ('DELETE_EXAM', 'Delete Exam'),
        ('GENERATE_HALL_TICKET', 'Generate Hall Ticket'),
        ('UPDATE_PROFILE', 'Update Profile'),
        ('SEND_NOTIFICATION', 'Send Notification'),
        ('APPROVE_LEAVE', 'Approve Leave'),
        ('REJECT_LEAVE', 'Reject Leave'),
        ('ADD_FEEDBACK', 'Add Feedback'),
        ('REPLY_FEEDBACK', 'Reply Feedback'),
        ('REQUEST_BOOK', 'Request Book'),
        ('OTHER', 'Other'),
    ]

    MODULE_CHOICES = [
        ('Authentication', 'Authentication'),
        ('Students', 'Students'),
        ('Staff', 'Staff'),
        ('Courses', 'Courses'),
        ('Subjects', 'Subjects'),
        ('Sessions', 'Sessions'),
        ('Marks', 'Marks'),
        ('Attendance', 'Attendance'),
        ('Library', 'Library'),
        ('Exams', 'Exams'),
        ('Notifications', 'Notifications'),
        ('Leave', 'Leave'),
        ('Feedback', 'Feedback'),
        ('Profile', 'Profile'),
        ('System', 'System'),
    ]

    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('faculty', 'Faculty'),
        ('student', 'Student'),
        ('anonymous', 'Anonymous'),
    ]

    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    user_id_display = models.CharField(max_length=20, blank=True, help_text="User ID for display even if user is deleted")
    user_role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='anonymous')
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, default='OTHER')
    module = models.CharField(max_length=50, choices=MODULE_CHOICES, default='System')
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        db_table = 'audit_logs'
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'

    def __str__(self):
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M')}] {self.user_role} - {self.action}"


class PredictiveAlert(models.Model):
    ALERT_TYPE_CHOICES = [
        ('attendance', 'Low Attendance Risk'),
        ('marks', 'Failing Subject Risk'),
        ('performance', 'Overall Performance Decline'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('acknowledged', 'Acknowledged'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='predictive_alerts')
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPE_CHOICES)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    title = models.CharField(max_length=200)
    message = models.TextField()
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, null=True, blank=True, related_name='alerts')
    metric_value = models.FloatField(help_text="The metric value that triggered the alert (e.g., attendance %, marks %)")
    threshold = models.FloatField(help_text="The threshold value that was crossed")
    recommendation = models.TextField(blank=True, help_text="Suggested action to resolve the issue")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    acknowledged_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_alerts')
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['student', 'alert_type', 'subject']
    
    def __str__(self):
        return f"[{self.get_severity_display()}] {self.title} - {self.student.admin.first_name} {self.student.admin.last_name}"
    
    def is_critical(self):
        return self.severity == 'critical'
    
    def days_since_created(self):
        from django.utils import timezone
        return (timezone.now() - self.created_at).days


@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        if instance.user_type == '1':
            Admin.objects.get_or_create(admin=instance)
        if instance.user_type == '2':
            Staff.objects.get_or_create(admin=instance)
        if instance.user_type == '3':
            Student.objects.get_or_create(admin=instance)


@receiver(post_save, sender=CustomUser)
def save_user_profile(sender, instance, **kwargs):
    try:
        if instance.user_type == '1':
            instance.admin.save()
        if instance.user_type == '2':
            instance.staff.save()
        if instance.user_type == '3':
            instance.student.save()
    except:
        pass

# todos
