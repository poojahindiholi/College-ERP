import os
os.environ['DJANGO_SETTINGS_MODULE'] = 'college_management_system.settings'
import django
django.setup()
from django.test import Client
c = Client()

# Test login page
r = c.get('/login/')
print('Login page:', r.status_code)

# Test home page (redirects to login if not authenticated)
r = c.get('/')
print('Home page:', r.status_code)

# Test signup page
r = c.get('/signup/')
print('Signup page:', r.status_code)

# Test admin login and dashboard
from main_app.models import CustomUser
admin_user = CustomUser.objects.filter(user_type='1').first()
if admin_user:
    c.force_login(admin_user)
    r = c.get('/dashboard/')
    print('Admin dashboard:', r.status_code)
    r = c.get('/manage-staff/')
    print('Manage staff:', r.status_code)
    r = c.get('/manage-student/')
    print('Manage student:', r.status_code)
    r = c.get('/add-staff/')
    print('Add staff:', r.status_code)
    r = c.get('/add-student/')
    print('Add student:', r.status_code)
    r = c.get('/exam/')
    print('Exam list:', r.status_code)

# Test staff pages
staff_user = CustomUser.objects.filter(user_type='2').first()
if staff_user:
    c.force_login(staff_user)
    r = c.get('/staff-home/')
    print('Staff home:', r.status_code)
    r = c.get('/staff-take-attendance/')
    print('Staff take attendance:', r.status_code)
    r = c.get('/staff-marks-entry/')
    print('Staff marks entry:', r.status_code)
    r = c.get('/add-book/')
    print('Add book:', r.status_code)
    r = c.get('/issue-book/')
    print('Issue book:', r.status_code)
    r = c.get('/view-issued-book/')
    print('View issued book:', r.status_code)

# Test student pages
student_user = CustomUser.objects.filter(user_type='3').first()
if student_user:
    c.force_login(student_user)
    r = c.get('/student-home/')
    print('Student home:', r.status_code)
    r = c.get('/student-view-attendance/')
    print('Student view attendance:', r.status_code)
    r = c.get('/student-view-result/')
    print('Student view result:', r.status_code)
    r = c.get('/view-books/')
    print('View books:', r.status_code)
    r = c.get('/student-exam-timetable/')
    print('Student exam timetable:', r.status_code)
    r = c.get('/student-grade-card/')
    print('Student grade card:', r.status_code)

print('All tests completed.')

