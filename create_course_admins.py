"""
Script to create 4 course-specific admins (BCA, BBA, MECH, CSE)
plus one Super Admin.
"""
import os
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from django.contrib.auth import get_user_model
from main_app.models import Admin, Course

User = get_user_model()

COURSE_ADMINS = [
    {'email': 'admin.bca@collegeerp.com', 'password': 'bca123', 'first_name': 'BCA', 'last_name': 'Admin', 'course_name': 'BCA'},
    {'email': 'admin.bba@collegeerp.com', 'password': 'bba123', 'first_name': 'BBA', 'last_name': 'Admin', 'course_name': 'BBA'},
    {'email': 'admin.mech@collegeerp.com', 'password': 'mech123', 'first_name': 'MECH', 'last_name': 'Admin', 'course_name': 'MECH'},
    {'email': 'admin.cse@collegeerp.com', 'password': 'cse123', 'first_name': 'CSE', 'last_name': 'Admin', 'course_name': 'CSE'},
]

def create_course_admin(data):
    course = Course.objects.filter(name__iexact=data['course_name']).first()
    if not course:
        print(f"WARNING: Course '{data['course_name']}' not found. Skipping {data['email']}.")
        return

    user, created = User.objects.get_or_create(
        email=data['email'],
        defaults={
            'first_name': data['first_name'],
            'last_name': data['last_name'],
            'user_type': '1',
            'is_superuser': False,
            'is_staff': True,
            'profile_pic': '86536394.jpg',
            'gender': 'M',
            'address': f"{data['course_name']} Admin Office",
            'department': data['course_name'].upper(),
            'phone': '1234567890'
        }
    )
    if created:
        user.set_password(data['password'])
        user.save()
        print(f"Created admin: {data['email']} / {data['password']} -> Course: {course.name}")
    else:
        print(f"Admin already exists: {data['email']}")

    admin_profile, _ = Admin.objects.get_or_create(admin=user)
    admin_profile.course = course
    admin_profile.is_super_admin = False
    admin_profile.save()
    print(f"  -> Linked to course: {course.name} (is_super_admin=False)")


def create_super_admin():
    user, created = User.objects.get_or_create(
        email='superadmin@collegeerp.com',
        defaults={
            'first_name': 'Super',
            'last_name': 'Admin',
            'user_type': '1',
            'is_superuser': True,
            'is_staff': True,
            'profile_pic': '86536394.jpg',
            'gender': 'M',
            'address': 'Main Admin Office',
            'department': 'ADMIN',
            'phone': '9999999999'
        }
    )
    if created:
        user.set_password('super123')
        user.save()
        print("Created super admin: superadmin@collegeerp.com / super123")
    else:
        print("Super admin already exists: superadmin@collegeerp.com")

    admin_profile, _ = Admin.objects.get_or_create(admin=user)
    admin_profile.is_super_admin = True
    admin_profile.save()
    print("  -> is_super_admin=True")


if __name__ == '__main__':
    print("=" * 60)
    print("Creating Course-Specific Admins")
    print("=" * 60)
    for data in COURSE_ADMINS:
        create_course_admin(data)
        print("-" * 40)

    print("\n" + "=" * 60)
    print("Creating Super Admin")
    print("=" * 60)
    create_super_admin()
    print("\nDone!")

