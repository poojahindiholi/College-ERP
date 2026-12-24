#!/usr/bin/env python3
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()
import random
from main_app.models import Course, Student, Mark, Subject, Session, Staff
from django.db.models import Sum

print("=== FIXING MARKS DATA FOR ALL STUDENTS ===")

courses = Course.objects.all()
default_session = Session.objects.first()
default_staff = Staff.objects.first() or Staff.objects.all().first()

total_created = 0

for course in courses:
    print(f"\nProcessing course: {course.name}")
    students = Student.objects.filter(course=course)
    subjects = Subject.objects.filter(course=course).order_by('id')[:6]
    
    print(f"  Students: {students.count()}, Subjects: {subjects.count()}")
    
    for student in students:
        print(f"    Student: {student.admin.first_name} {student.admin.last_name} ({student.usn})")
        
        existing_marks = Mark.objects.filter(student=student).count()
        if existing_marks > 0:
            print(f"      Marks exist ({existing_marks}), skipping...")
            continue
            
        for subject in subjects:
            # Internal
            Mark.objects.update_or_create(
                student=student, subject=subject, exam_type='Internal',
                defaults={
                    'marks_obtained': round(random.uniform(15, 25), 1),
                    'max_marks': 25,
                    'semester': 1,
                    'session': default_session,
                    'entered_by': default_staff
                }
            )
            # External
            Mark.objects.update_or_create(
                student=student, subject=subject, exam_type='External',
                defaults={
                    'marks_obtained': round(random.uniform(45, 75), 1),
                    'max_marks': 75,
                    'semester': 1,
                    'session': default_session,
                    'entered_by': default_staff
                }
            )
            total_created += 2
        
        print(f"      Created 12 marks (6 Internal + 6 External)")
    
print(f"\n=== TOTAL MARKS RECORDS CREATED: {total_created} ===")
print("Visit http://127.0.0.1:8000/student-view-result/ NOW - marks/grades will show!")
