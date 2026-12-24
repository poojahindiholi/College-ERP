from django import forms
from django.forms.widgets import DateInput, TextInput

from .models import *
from . import models


class FormSettings(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(FormSettings, self).__init__(*args, **kwargs)
        # Here make some changes such as:
        for field in self.visible_fields():
            field.field.widget.attrs['class'] = 'form-control'


class CustomUserForm(FormSettings):
    email = forms.EmailField(required=True)
    gender = forms.ChoiceField(choices=[('M', 'Male'), ('F', 'Female')])
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)
    address = forms.CharField(widget=forms.Textarea)
    password = forms.CharField(widget=forms.PasswordInput)
    widget = {
        'password': forms.PasswordInput(),
    }
    profile_pic = forms.ImageField()

    def __init__(self, *args, **kwargs):
        super(CustomUserForm, self).__init__(*args, **kwargs)

        if kwargs.get('instance'):
            instance = kwargs.get('instance').admin.__dict__
            self.fields['password'].required = False
            for field in CustomUserForm.Meta.fields:
                self.fields[field].initial = instance.get(field)
            if self.instance.pk is not None:
                self.fields['password'].widget.attrs['placeholder'] = "Fill this only if you wish to update password"

    def clean_email(self, *args, **kwargs):
        formEmail = self.cleaned_data['email'].lower()
        if self.instance.pk is None:  # Insert
            if CustomUser.objects.filter(email=formEmail).exists():
                raise forms.ValidationError(
                    "The given email is already registered")
        else:  # Update
            dbEmail = self.Meta.model.objects.get(
                id=self.instance.pk).admin.email.lower()
            if dbEmail != formEmail:  # There has been changes
                if CustomUser.objects.filter(email=formEmail).exists():
                    raise forms.ValidationError("The given email is already registered")

        return formEmail

    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'gender',  'password','profile_pic', 'address' ]


class StudentForm(CustomUserForm):
    subjects = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        widget=forms.SelectMultiple(attrs={'class': 'form-control', 'size': '8'}),
        label="Subjects",
        help_text="Select exactly 6 subjects from the student's course."
    )

    def __init__(self, *args, **kwargs):
        super(StudentForm, self).__init__(*args, **kwargs)
        # If form is bound with POST data, filter subjects by submitted course
        if self.data.get('course'):
            try:
                course = Course.objects.get(id=self.data['course'])
                self.fields['subjects'].queryset = Subject.objects.filter(course=course)
            except (Course.DoesNotExist, ValueError):
                self.fields['subjects'].queryset = Subject.objects.none()
        elif self.instance and self.instance.pk and self.instance.course_id:
            self.fields['subjects'].queryset = Subject.objects.filter(course=self.instance.course)
        else:
            self.fields['subjects'].queryset = Subject.objects.none()

    def clean(self):
        cleaned_data = super().clean()
        subjects = cleaned_data.get('subjects')
        course = cleaned_data.get('course')

        if course is not None:
            if subjects is None or (hasattr(subjects, 'count') and subjects.count() != 6):
                raise forms.ValidationError("A student must be enrolled in exactly 6 subjects.")
            for subject in subjects:
                if subject.course != course:
                    raise forms.ValidationError(f"Subject '{subject.name}' does not belong to the selected course.")

        return cleaned_data

    class Meta(CustomUserForm.Meta):
        model = Student
        fields = CustomUserForm.Meta.fields + \
            ['course', 'session', 'subjects']


class AdminForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(AdminForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Admin
        fields = CustomUserForm.Meta.fields + ['course', 'is_super_admin']


class StaffForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(StaffForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Staff
        fields = CustomUserForm.Meta.fields + \
            ['course' ]


class CourseForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(CourseForm, self).__init__(*args, **kwargs)

    class Meta:
        fields = ['name']
        model = Course


class SubjectForm(FormSettings):

    def __init__(self, *args, **kwargs):
        super(SubjectForm, self).__init__(*args, **kwargs)

    class Meta:
        model = Subject
        fields = ['name', 'staff', 'course']


class SessionForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(SessionForm, self).__init__(*args, **kwargs)

    class Meta:
        model = Session
        fields = '__all__'
        widgets = {
            'start_year': DateInput(attrs={'type': 'date'}),
            'end_year': DateInput(attrs={'type': 'date'}),
        }


class LeaveReportStaffForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(LeaveReportStaffForm, self).__init__(*args, **kwargs)

    class Meta:
        model = LeaveReportStaff
        fields = ['date', 'message']
        widgets = {
            'date': DateInput(attrs={'type': 'date'}),
        }


class FeedbackStaffForm(FormSettings):

    def __init__(self, *args, **kwargs):
        super(FeedbackStaffForm, self).__init__(*args, **kwargs)

    class Meta:
        model = FeedbackStaff
        fields = ['feedback']


class LeaveReportStudentForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(LeaveReportStudentForm, self).__init__(*args, **kwargs)

    class Meta:
        model = LeaveReportStudent
        fields = ['date', 'message']
        widgets = {
            'date': DateInput(attrs={'type': 'date'}),
        }


class FeedbackStudentForm(FormSettings):

    def __init__(self, *args, **kwargs):
        super(FeedbackStudentForm, self).__init__(*args, **kwargs)

    class Meta:
        model = FeedbackStudent
        fields = ['feedback']


class StudentEditForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(StudentEditForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Student
        fields = CustomUserForm.Meta.fields 


class StaffEditForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(StaffEditForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Staff
        fields = CustomUserForm.Meta.fields


class EditResultForm(FormSettings):
    session_list = Session.objects.all()
    session_year = forms.ModelChoiceField(
        label="Session Year", queryset=session_list, required=True)

    def __init__(self, *args, **kwargs):
        super(EditResultForm, self).__init__(*args, **kwargs)

    class Meta:
        model = StudentResult
        fields = ['session_year', 'subject', 'student', 'test', 'exam', 'grade', 'sgpa']


class ExamForm(FormSettings):
    class Meta:
        model = Exam
        fields = '__all__'
        widgets = {
            'date': DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
        }


#todos
# class TodoForm(forms.ModelForm):
#     class Meta:
#         model=Todo
#         fields=["title","is_finished"]

class BookForm(FormSettings):
    class Meta:
        model = Book
        fields = ['name', 'author', 'isbn', 'category', 'course', 'subject', 'total_copies']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Enter Book Name'}),
            'author': forms.TextInput(attrs={'placeholder': 'Enter Author Name'}),
            'isbn': forms.NumberInput(attrs={'placeholder': 'Enter ISBN Number'}),
            'category': forms.TextInput(attrs={'placeholder': 'Enter Category'}),
        }

#issue book

class IssueBookForm(forms.Form):
    BORROWER_TYPE_CHOICES = [
        ('student', 'Student'),
        ('staff', 'Staff'),
    ]
    borrower_type = forms.ChoiceField(choices=BORROWER_TYPE_CHOICES, label="Borrower Type", widget=forms.Select(attrs={'class': 'form-control'}))
    book = forms.ModelChoiceField(queryset=models.Book.objects.filter(available_copies__gt=0), empty_label="Select Book", label="Book")
    borrower = forms.ChoiceField(choices=[], label="Borrower", widget=forms.Select(attrs={'class': 'form-control'}))
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super(IssueBookForm, self).__init__(*args, **kwargs)
        self.fields['book'].widget.attrs.update({'class': 'form-control'})
        self.fields['borrower_type'].widget.attrs.update({'class': 'form-control'})
        self.fields['borrower'].widget.attrs.update({'class': 'form-control'})
        
        # Determine course filter based on user
        course_filter = None
        if self.user:
            if str(self.user.user_type) == '1' and hasattr(self.user, 'admin'):
                admin = self.user.admin
                if admin.course and not admin.is_super_admin:
                    course_filter = admin.course
            elif str(self.user.user_type) == '2' and hasattr(self.user, 'staff'):
                course_filter = self.user.staff.course
        
        # Populate borrower choices based on borrower_type if data is present
        if self.data.get('borrower_type') == 'student':
            students = models.Student.objects.all()
            if course_filter:
                students = students.filter(course=course_filter)
            self.fields['borrower'].choices = [(s.id, f"{s.admin.first_name} {s.admin.last_name} ({s.usn or 'No USN'})") for s in students]
        elif self.data.get('borrower_type') == 'staff':
            staff = models.Staff.objects.all()
            if course_filter:
                staff = staff.filter(course=course_filter)
            self.fields['borrower'].choices = [(s.id, f"{s.admin.first_name} {s.admin.last_name} ({s.employee_id or 'No ID'})") for s in staff]
        else:
            self.fields['borrower'].choices = []
    
    def clean(self):
        cleaned_data = super().clean()
        book = cleaned_data.get('book')
        if book and book.available_copies <= 0:
            raise forms.ValidationError("This book is not available for issuing.")
        return cleaned_data


class SignupForm(forms.Form):
    USER_TYPE_CHOICES = [
        ('1', 'Admin'),
        ('2', 'Faculty'),
        ('3', 'Student'),
    ]

    full_name = forms.CharField(max_length=100, required=True, label='Full Name')
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=10, min_length=10, required=True, label='Phone Number')
    password = forms.CharField(widget=forms.PasswordInput, min_length=8, required=True)
    confirm_password = forms.CharField(widget=forms.PasswordInput, required=True)
    user_type = forms.ChoiceField(choices=USER_TYPE_CHOICES, widget=forms.HiddenInput, required=True)
    
    # Role-specific - conditionally validated
    admin_id = forms.CharField(max_length=50, required=False)
    secret_key = forms.CharField(widget=forms.PasswordInput, required=False)
    employee_id = forms.CharField(max_length=50, required=False)
    faculty_department = forms.CharField(max_length=100, required=False)
    designation = forms.CharField(max_length=100, required=False)
    usn_roll_number = forms.CharField(max_length=50, required=False)
    student_department = forms.CharField(max_length=100, required=False)
    year_semester = forms.CharField(max_length=50, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number'].replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
        if len(phone) != 10 or not phone.isdigit():
            raise forms.ValidationError('Phone number must be exactly 10 digits.')
        return phone

    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError('Passwords do not match.')
        if len(password) < 8:
            raise forms.ValidationError('Password must be at least 8 characters.')
        return confirm_password

    def clean(self):
        cleaned_data = super().clean()
        user_type = cleaned_data.get('user_type')
        
        # Role-specific validation
        if user_type == '1':  # Admin
            if not cleaned_data.get('admin_id'):
                raise forms.ValidationError('Admin ID is required.')
            if not cleaned_data.get('secret_key'):
                raise forms.ValidationError('Secret Key is required.')
        elif user_type == '2':  # Faculty
            if not cleaned_data.get('employee_id'):
                raise forms.ValidationError('Employee ID is required.')
            if not cleaned_data.get('faculty_department'):
                raise forms.ValidationError('Department is required.')
            if not cleaned_data.get('designation'):
                raise forms.ValidationError('Designation is required.')
        elif user_type == '3':  # Student
            if not cleaned_data.get('usn_roll_number'):
                raise forms.ValidationError('USN/Roll Number is required.')
            if not cleaned_data.get('student_department'):
                raise forms.ValidationError('Department is required.')
            if not cleaned_data.get('year_semester'):
                raise forms.ValidationError('Year/Semester is required.')
        
        return cleaned_data


class MarkEntryForm(FormSettings):
    EXAM_TYPE_CHOICES = [
        ('Internal', 'Internal'),
        ('External', 'External'),
        ('Assignment', 'Assignment'),
    ]

    exam_type = forms.ChoiceField(choices=EXAM_TYPE_CHOICES, required=True)
    marks_obtained = forms.DecimalField(max_digits=5, decimal_places=2, min_value=0, required=True)
    max_marks = forms.DecimalField(max_digits=5, decimal_places=2, min_value=1, initial=100.00, required=True)
    semester = forms.IntegerField(min_value=1, max_value=12, required=True)
    student_id = forms.IntegerField(widget=forms.HiddenInput(), required=False)

    class Meta:
        model = Mark
        fields = ['student', 'subject', 'exam_type', 'marks_obtained', 'max_marks', 'semester', 'session']

    def __init__(self, *args, **kwargs):
        super(MarkEntryForm, self).__init__(*args, **kwargs)
        self.fields['student'].queryset = Student.objects.all()
        self.fields['subject'].queryset = Subject.objects.all()
        self.fields['session'].queryset = Session.objects.all()
        self.fields['session'].required = False
        if 'student' in self.fields:
            self.fields['student'].widget.attrs['class'] = 'form-control'
        if 'subject' in self.fields:
            self.fields['subject'].widget.attrs['class'] = 'form-control'
        if 'session' in self.fields:
            self.fields['session'].widget.attrs['class'] = 'form-control'
        if 'exam_type' in self.fields:
            self.fields['exam_type'].widget.attrs['class'] = 'form-control'
        if 'marks_obtained' in self.fields:
            self.fields['marks_obtained'].widget.attrs['class'] = 'form-control'
        if 'max_marks' in self.fields:
            self.fields['max_marks'].widget.attrs['class'] = 'form-control'
        if 'semester' in self.fields:
            self.fields['semester'].widget.attrs['class'] = 'form-control'

    def clean(self):
        cleaned_data = super().clean()
        marks_obtained = cleaned_data.get('marks_obtained')
        max_marks = cleaned_data.get('max_marks')
        if marks_obtained is not None and max_marks is not None:
            if float(marks_obtained) > float(max_marks):
                raise forms.ValidationError('Marks obtained cannot exceed maximum marks.')
        return cleaned_data


class MarkFilterForm(forms.Form):
    EXAM_TYPE_CHOICES = [
        ('', 'All'),
        ('Internal', 'Internal'),
        ('External', 'External'),
        ('Assignment', 'Assignment'),
    ]

    student = forms.ModelChoiceField(queryset=Student.objects.all(), required=False, empty_label='All Students')
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), required=False, empty_label='All Subjects')
    semester = forms.IntegerField(min_value=1, max_value=12, required=False)
    exam_type = forms.ChoiceField(choices=EXAM_TYPE_CHOICES, required=False)

    def __init__(self, *args, **kwargs):
        super(MarkFilterForm, self).__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs['class'] = 'form-control'
