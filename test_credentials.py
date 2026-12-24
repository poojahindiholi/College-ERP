import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.EmailBackend import EmailBackend
from main_app.models import CustomUser

# Test student
student_email = 'student1@kim.com'
user = EmailBackend.authenticate(None, username=student_email, password='studpass123')
print(f'Student auth ({student_email}):', user is not None, 'type:', user.user_type if user else None)

# Test staff
staff_email = 'staff1@ramirez-frye.net'
user2 = EmailBackend.authenticate(None, username=staff_email, password='staffpass123')
print(f'Staff auth ({staff_email}):', user2 is not None, 'type:', user2.user_type if user2 else None)

# List a few more working credentials
print('\n--- Student Credentials (Password: studpass123) ---')
for u in CustomUser.objects.filter(user_type='3')[:5]:
    print(f'Email: {u.email}')

print('\n--- Staff Credentials (Password: staffpass123) ---')
for u in CustomUser.objects.filter(user_type='2')[:5]:
    print(f'Email: {u.email}')

