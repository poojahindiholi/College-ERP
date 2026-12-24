import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Admin, Student, Staff, Subject

# Simulate BCA admin
bca_admin = Admin.objects.get(admin__email='admin.bca@collegeerp.com')
admin_course = bca_admin.course

print(f"Admin: {bca_admin.admin.email}")
print(f"Course: {admin_course}")
print(f"is_super_admin: {bca_admin.is_super_admin}")
print()

# Test filtering exactly as in admin_home
staff_qs = Staff.objects.filter(course=admin_course) if admin_course else Staff.objects.all()
student_qs = Student.objects.filter(course=admin_course) if admin_course else Student.objects.all()
subject_qs = Subject.objects.filter(course=admin_course) if admin_course else Subject.objects.all()

print(f"Total Staff (filtered): {staff_qs.count()}")
print(f"Total Students (filtered): {student_qs.count()}")
print(f"Total Subjects (filtered): {subject_qs.count()}")
print()

print("Staff:")
for s in staff_qs:
    print(f"  - {s.admin.first_name} {s.admin.last_name} ({s.course})")

print("Students:")
for s in student_qs[:5]:
    print(f"  - {s.admin.first_name} {s.admin.last_name} ({s.course})")

print("Subjects:")
for s in subject_qs:
    print(f"  - {s.name} ({s.course})")

