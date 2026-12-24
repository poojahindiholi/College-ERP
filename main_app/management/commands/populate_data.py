
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.templatetags.static import static
from faker import Faker
import random
from datetime import date
from main_app.models import CustomUser, Student, Staff, Admin, Course, Session, Subject, Attendance, AttendanceReport

User = get_user_model()

fake = Faker()

DEPARTMENTS = ['BCA']
DESIGNATIONS = ['Assistant Professor', 'Associate Professor', 'HOD', 'Lecturer']
SEMESTERS = list(range(1, 9))
ADMIN_CODES = ['ADMIN001', 'ADMIN002', 'ADMIN003', 'ADMIN004', 'ADMIN005']
USN_PREFIXES = ['1BC']
EMPLOYEE_PREFIXES = ['EMP']
DEFAULT_PROFILE_PIC = '/media/images/default_profile.jpg'  # Relative media URL for placeholder

class Command(BaseCommand):
    help = 'Populate database with sample College ERP data'

    def handle(self, *args, **options):
        # Create sample Courses if not exist
        courses = []
        for dept in DEPARTMENTS:
            course, created = Course.objects.get_or_create(name=dept, defaults={'created_at': date.today()})
            courses.append(course)
            self.stdout.write(self.style.SUCCESS(f'Created/Used Course: {course}'))

        # Create sample Sessions
        session, created = Session.objects.get_or_create(
            start_year=date(2024, 8, 1),
            end_year=date(2025, 5, 31)
        )
        self.stdout.write(self.style.SUCCESS(f'Created/Used Session: {session}'))

        # Track created HOD emails/passwords for testing
        hod_creds = []

        # Create 5 Admins (HOD, user_type=1)
        for i in range(5):
            email = fake.email()
            full_name = fake.name()
            first_name, last_name = full_name.split(' ', 1) if ' ' in full_name else (full_name, '')
            phone = fake.phone_number()[:15]
            password = 'hodpass123'  # Fixed simple password for testing
            admin_code = ADMIN_CODES[i]

            user = User.objects.create_user(
                email=email,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                department=DEPARTMENTS[0],
                password=password,
                user_type='1',
                gender=random.choice(['M', 'F']),
                profile_pic=DEFAULT_PROFILE_PIC  # Fix: Add required profile_pic
            )
            # Manually create Admin profile if signal failed (timing issue)
            admin_profile, created = Admin.objects.get_or_create(admin=user)
            if created:
                self.stdout.write(self.style.WARNING(f'Created Admin profile for {email}'))
            admin_profile.admin_code = admin_code
            admin_profile.save()
            hod_creds.append(f"Admin {i+1}: {email} / {password}")
            self.stdout.write(self.style.SUCCESS(f'Created Admin/HOD: {full_name} ({email})'))

        # Create 10 Faculty/Staff (user_type=2)
        for i in range(10):
            email = f"staff{i+1}@{fake.domain_name()}"
            full_name = fake.name()
            first_name, last_name = full_name.split(' ', 1) if ' ' in full_name else (full_name, '')
            phone = fake.phone_number()[:15]
            password = 'staffpass123'
            dept = DEPARTMENTS[0]
            course_idx = 0
            course = courses[course_idx]
            designation = random.choice(DESIGNATIONS)
            employee_id = f"{EMPLOYEE_PREFIXES[0]}{random.randint(1000,9999)}"

            user = User.objects.create_user(
                email=email,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                department=dept,
                password=password,
                user_type='2',
                gender=random.choice(['M', 'F']),
                profile_pic=DEFAULT_PROFILE_PIC
            )
            # Manually create Staff profile if signal failed
            staff_profile, created = Staff.objects.get_or_create(admin=user)
            if created:
                self.stdout.write(self.style.WARNING(f'Created Staff profile for {email}'))
            staff_profile.course = course
            staff_profile.designation = designation
            staff_profile.employee_id = employee_id
            staff_profile.save()
            self.stdout.write(self.style.SUCCESS(f'Created Staff: {full_name} ({email}, {designation})'))

        # Create 50 Students (user_type=3)
        used_usns = set()
        for i in range(50):
            email = f"student{i+1}@{fake.domain_name()}"
            full_name = fake.name()
            first_name, last_name = full_name.split(' ', 1) if ' ' in full_name else (full_name, '')
            phone = fake.phone_number()[:15]
            password = 'studpass123'
            dept = DEPARTMENTS[0]
            course_idx = 0
            course = courses[course_idx]
            semester = random.choice(SEMESTERS)
            while True:
                usn = f"{random.choice(USN_PREFIXES)}{random.randint(100000,999999)}"
                if usn not in used_usns:
                    used_usns.add(usn)
                    break

            user = User.objects.create_user(
                email=email,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                department=dept,
                password=password,
                user_type='3',
                gender=random.choice(['M', 'F']),
                profile_pic=DEFAULT_PROFILE_PIC
            )
            # Manually create Student profile if signal failed
            student_profile, created = Student.objects.get_or_create(admin=user)
            if created:
                self.stdout.write(self.style.WARNING(f'Created Student profile for {email}'))
            student_profile.course = course
            student_profile.session = session
            student_profile.semester = semester
            student_profile.usn = usn
            student_profile.save()
            self.stdout.write(self.style.SUCCESS(f'Created Student {i+1}/50: {full_name} (USN: {usn}, Sem: {semester}, Dept: {dept})'))

        # Create subjects for BCA
        bca_course = courses[0]
        all_staff = list(Staff.objects.all())
        subject_names = ['Algorithms', 'Data Structures', 'Operating Systems', 'Database Management Systems', 'Computer Networks', 'Software Engineering', 'Web Programming', 'Discrete Mathematics', 'Computer Organization', 'Java Programming', 'Python Programming']
        created_subjects = []
        for subject_name in subject_names:
            if all_staff:
                staff = random.choice(all_staff)
                subject, created = Subject.objects.get_or_create(
                    name=subject_name,
                    staff=staff,
                    course=bca_course
                )
                if created:
                    self.stdout.write(self.style.SUCCESS(f'Created Subject: {subject_name}'))
                created_subjects.append(subject)

        # Assign exactly 6 subjects to each student from their course
        all_students = list(Student.objects.filter(course=bca_course))
        for student in all_students:
            if created_subjects:
                assigned = random.sample(created_subjects, min(6, len(created_subjects)))
                student.subjects.set(assigned)
                self.stdout.write(self.style.SUCCESS(f'Assigned {len(assigned)} subjects to {student.admin.first_name} {student.admin.last_name}'))

        # Seed sample Attendance records for each subject (last 30 days)
        from datetime import timedelta
        today = date.today()
        attendance_dates = [today - timedelta(days=i) for i in range(30)]

        for subject in created_subjects:
            for att_date in attendance_dates:
                attendance, created = Attendance.objects.get_or_create(
                    session=session,
                    subject=subject,
                    date=att_date
                )
                if created:
                    # Mark attendance for all students enrolled in this subject
                    enrolled_students = list(Student.objects.filter(subjects=subject))
                    reports = []
                    for student in enrolled_students:
                        # 75% present probability
                        status = random.random() < 0.75
                        reports.append(AttendanceReport(
                            student=student,
                            attendance=attendance,
                            status=status
                        ))
                    if reports:
                        AttendanceReport.objects.bulk_create(reports)
            self.stdout.write(self.style.SUCCESS(f'Seeded attendance for {subject.name}'))

        self.stdout.write(self.style.SUCCESS('✅ Data population completed!'))
        self.stdout.write(self.style.WARNING('HOD Login Creds (for custom admin dashboard):'))
        for cred in hod_creds:
            self.stdout.write(self.style.WARNING(cred))
        self.stdout.write(
            self.style.SUCCESS(
                '\nCounts: python manage.py shell -c "from main_app.models import CustomUser; '
                'print(f\"Admins/HOD: {{CustomUser.objects.filter(user_type=1).count()}} | '
                'Staff: {{CustomUser.objects.filter(user_type=2).count()}} | '
                'Students: {{CustomUser.objects.filter(user_type=3).count()}}\")"'
            )
        )

