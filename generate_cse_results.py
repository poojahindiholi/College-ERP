import os
import random
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
django.setup()

from main_app.models import Student, StudentResult, Subject, Course, Staff

def generate_cse_results():
    print("=== Generating CSE Student Results ===\n")
    
    # Find CSE course and students
    cse_course = Course.objects.filter(name__icontains='CSE').first()
    if not cse_course:
        print("No CSE course found!")
        return
    
    cse_students = Student.objects.filter(course=cse_course)
    print(f"Found {cse_students.count()} CSE students")
    
    if not cse_students.exists():
        print("No CSE students found!")
        return
    
    # Get CSE subjects
    cse_subjects = Subject.objects.filter(course=cse_course)[:6]
    print(f"Using {len(cse_subjects)} CSE subjects: {[s.name for s in cse_subjects]}")
    
    default_staff = Staff.objects.first()
    
    created = 0
    updated = 0
    
    for student in cse_students:
        print(f"Processing {student.admin.first_name} {student.admin.last_name} ({student.usn or 'No USN'})")
        
        # Enroll in all subjects
        for subject in cse_subjects:
            student.subjects.add(subject)
        
        # Create/update results
        for subject in cse_subjects:
            test = round(random.uniform(10, 30), 1)
            exam = round(random.uniform(30, 70), 1)
            total = test + exam
            
            grade, sgpa = ('A+', 10.0) if total >= 90 else \
                         ('A', 9.0) if total >= 80 else \
                         ('B', 8.0) if total >= 70 else \
                         ('C', 7.0) if total >= 60 else \
                         ('D', 6.0) if total >= 50 else \
                         ('F', 0.0)
            
            result, is_new = StudentResult.objects.update_or_create(
                student=student,
                subject=subject,
                defaults={'test': test, 'exam': exam, 'grade': grade, 'sgpa': sgpa}
            )
            if is_new:
                created += 1
            else:
                updated += 1
        
        print("  ✓ 6 subjects updated\n")
    
    print(f"=== CSE Results Generated! ===")
    print(f"Created: {created}, Updated: {updated}")

if __name__ == '__main__':
    generate_cse_results()
