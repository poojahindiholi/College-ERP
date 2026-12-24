import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Admin, Course, Student, Staff

print("=== ALL ADMINS ===")
for a in Admin.objects.all():
    print(f"  {a.admin.email} -> course={a.course}, is_super_admin={a.is_super_admin}")

print("\n=== ALL COURSES ===")
for c in Course.objects.all():
    print(f"  {c.id}: {c.name}")

print("\n=== STUDENTS BY COURSE ===")
for c in Course.objects.all():
    count = Student.objects.filter(course=c).count()
    print(f"  {c.name}: {count} students")

print("\n=== STAFF BY COURSE ===")
for c in Course.objects.all():
    count = Staff.objects.filter(course=c).count()
    print(f"  {c.name}: {count} staff")

