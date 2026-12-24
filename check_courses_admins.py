import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Course, Admin

print('=== Courses ===')
for c in Course.objects.all():
    print(f'  {c.id}: {c.name}')
print()
print('=== Admins ===')
for a in Admin.objects.select_related('admin', 'course').all():
    course_name = a.course.name if a.course else 'None'
    print(f'  {a.admin.email} | Course: {course_name} | Super: {a.is_super_admin}')
