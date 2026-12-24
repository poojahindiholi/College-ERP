import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from django.contrib.auth import get_user_model
from main_app.models import Student, Staff, Course, Session

User = get_user_model()

# Ensure course and session exist
course, _ = Course.objects.get_or_create(name='BCA')
session, _ = Session.objects.get_or_create(start_year='2024-08-01', end_year='2025-05-31')

# Create clean Student test user
student_user, created = User.objects.get_or_create(
    email='student@collegeerp.com',
    defaults={
        'first_name': 'Test',
        'last_name': 'Student',
        'user_type': '3',
        'gender': 'M',
        'address': 'Student Address',
        'department': 'BCA',
        'phone': '1234567890'
    }
)
if created:
    student_user.set_password('studpass123')
    student_user.save()
    print('Created student@collegeerp.com')
else:
    student_user.set_password('studpass123')
    student_user.save()
    print('Updated password for student@collegeerp.com')

student_profile, _ = Student.objects.get_or_create(admin=student_user)
student_profile.course = course
student_profile.session = session
student_profile.semester = 1
student_profile.usn = '1BC000001'
student_profile.save()

# Create clean Faculty test user
faculty_user, created = User.objects.get_or_create(
    email='faculty@collegeerp.com',
    defaults={
        'first_name': 'Test',
        'last_name': 'Faculty',
        'user_type': '2',
        'gender': 'F',
        'address': 'Faculty Address',
        'department': 'BCA',
        'phone': '0987654321'
    }
)
if created:
    faculty_user.set_password('staffpass123')
    faculty_user.save()
    print('Created faculty@collegeerp.com')
else:
    faculty_user.set_password('staffpass123')
    faculty_user.save()
    print('Updated password for faculty@collegeerp.com')

staff_profile, _ = Staff.objects.get_or_create(admin=faculty_user)
staff_profile.course = course
staff_profile.designation = 'Assistant Professor'
staff_profile.employee_id = 'EMP0001'
staff_profile.save()

# Verify both logins
from main_app.EmailBackend import EmailBackend
s = EmailBackend.authenticate(None, username='student@collegeerp.com', password='studpass123')
f = EmailBackend.authenticate(None, username='faculty@collegeerp.com', password='staffpass123')
print(f'\nStudent login works: {s is not None} (type={s.user_type if s else None})')
print(f'Faculty login works: {f is not None} (type={f.user_type if f else None})')

