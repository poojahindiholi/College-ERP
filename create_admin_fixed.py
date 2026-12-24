import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from main_app.models import Admin
User = get_user_model()
user, created = User.objects.get_or_create(
    email='admin@collegeerp.com',
    defaults={
        'first_name': 'Admin',
        'last_name': 'User',
        'user_type': '1',
        'is_superuser': True,
        'is_staff': True,
        'profile_pic': '86536394.jpg',
        'gender': 'M',
        'address': 'Admin Address',
        'department': 'ADMIN',
        'phone': '1234567890'
    }
)
if created:
    user.set_password('admin123')
    user.save()
    print('Admin created successfully: admin@collegeerp.com / admin123')
else:
    print('Admin already exists: admin@collegeerp.com')
Admin.objects.get_or_create(admin=user)
print('Admin profile created')
print('Superuser status:', user.is_superuser)
print('User type:', user.user_type)
