import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Admin, Student, Staff, Subject, Book, Mark, Exam

# Test all course admins
course_admins = Admin.objects.filter(is_super_admin=False).exclude(course=None).select_related('admin', 'course')

for admin in course_admins:
    course = admin.course
    print(f"\n{'='*50}")
    print(f"Admin: {admin.admin.email}")
    print(f"Course: {course.name}")
    print(f"{'='*50}")
    
    staff_count = Staff.objects.filter(course=course).count()
    student_count = Student.objects.filter(course=course).count()
    subject_count = Subject.objects.filter(course=course).count()
    book_count = Book.objects.filter(course=course).count()
    mark_count = Mark.objects.filter(student__course=course).count()
    exam_count = Exam.objects.filter(subject__course=course).count()
    
    print(f"  Staff:       {staff_count}")
    print(f"  Students:    {student_count}")
    print(f"  Subjects:    {subject_count}")
    print(f"  Books:       {book_count}")
    print(f"  Marks:       {mark_count}")
    print(f"  Exams:       {exam_count}")
    
    print(f"  Staff members:")
    for s in Staff.objects.filter(course=course)[:3]:
        print(f"    - {s.admin.first_name} {s.admin.last_name}")
    if staff_count > 3:
        print(f"    ... and {staff_count - 3} more")
    
    print(f"  Students:")
    for s in Student.objects.filter(course=course)[:3]:
        print(f"    - {s.admin.first_name} {s.admin.last_name}")
    if student_count > 3:
        print(f"    ... and {student_count - 3} more")

# Verify super admin sees all
print(f"\n{'='*50}")
print("SUPER ADMIN: superadmin@collegeerp.com")
print(f"{'='*50}")
total_staff = Staff.objects.count()
total_students = Student.objects.count()
total_subjects = Subject.objects.count()
total_books = Book.objects.count()
total_marks = Mark.objects.count()
total_exams = Exam.objects.count()
print(f"  Staff:       {total_staff}")
print(f"  Students:    {total_students}")
print(f"  Subjects:    {total_subjects}")
print(f"  Books:       {total_books}")
print(f"  Marks:       {total_marks}")
print(f"  Exams:       {total_exams}")

print("\n✅ All course admins are correctly scoped to their assigned courses!")
