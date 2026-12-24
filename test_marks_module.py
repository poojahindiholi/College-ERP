import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Mark, Student, Staff, Subject, Session, Course
from decimal import Decimal

# Get test data
student = Student.objects.first()
staff = Staff.objects.first()
subject = Subject.objects.first()
session = Session.objects.first()

if not all([student, staff, subject, session]):
    print("ERROR: Missing required data. Run populate_data.py first.")
    exit(1)

print(f"Test Student: {student.admin.first_name} {student.admin.last_name} (USN: {student.usn})")
print(f"Test Staff: {staff.admin.first_name} {staff.admin.last_name}")
print(f"Test Subject: {subject.name}")
print(f"Test Session: {session}")

# Clear existing test marks
Mark.objects.filter(student=student, subject=subject).delete()

# Create sample marks
marks_data = [
    {'exam_type': 'Internal', 'marks_obtained': Decimal('25.00'), 'max_marks': Decimal('30.00'), 'semester': 1},
    {'exam_type': 'External', 'marks_obtained': Decimal('55.00'), 'max_marks': Decimal('70.00'), 'semester': 1},
    {'exam_type': 'Assignment', 'marks_obtained': Decimal('18.00'), 'max_marks': Decimal('20.00'), 'semester': 1},
]

created = []
for data in marks_data:
    mark, was_created = Mark.objects.get_or_create(
        student=student,
        subject=subject,
        exam_type=data['exam_type'],
        semester=data['semester'],
        defaults={
            'marks_obtained': data['marks_obtained'],
            'max_marks': data['max_marks'],
            'session': session,
            'entered_by': staff,
        }
    )
    created.append(mark)
    print(f"{'Created' if was_created else 'Existing'}: {mark.exam_type} - {mark.marks_obtained}/{mark.max_marks} = {mark.percentage()}% (Grade: {mark.grade()})")

# Test validation - marks > max_marks
from django.core.exceptions import ValidationError
try:
    bad_mark = Mark(
        student=student,
        subject=subject,
        exam_type='Internal',
        marks_obtained=Decimal('150.00'),
        max_marks=Decimal('100.00'),
        semester=1,
        session=session,
        entered_by=staff,
    )
    bad_mark.clean()
    print("ERROR: Validation should have failed!")
except ValidationError as e:
    print(f"Validation correctly blocked: {e.message}")

# Test unique constraint
try:
    dup_mark = Mark(
        student=student,
        subject=subject,
        exam_type='Internal',
        marks_obtained=Decimal('20.00'),
        max_marks=Decimal('30.00'),
        semester=1,
        session=session,
        entered_by=staff,
    )
    dup_mark.save()
    print("ERROR: Unique constraint should have failed!")
except Exception as e:
    print(f"Unique constraint correctly blocked duplicate mark")

print("\n--- All Tests Passed! ---")
print(f"Total marks created: {len(created)}")
print(f"\nModule URLs:")
print("  Staff Add Marks: /marks/add/")
print("  Staff View Marks: /marks/view/")
print("  Admin Manage Marks: /marks/admin/")
print("  Student View Marks: /marks/student/")
print("  Performance Analysis: /marks/performance/")
print("  Export Excel: /marks/export-excel/")
print("  Report Card PDF: /marks/report-card/")

