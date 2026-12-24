import os
import random
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
django.setup()

from main_app.models import Student, Mark, Subject, Course, Staff, Session

def generate_cse_marks():
    print("=== Generating CSE Student MARKS (Internal/External) ===")
    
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
    
    # Get CSE subjects (exactly 6)
    cse_subjects = Subject.objects.filter(course=cse_course).order_by('id')[:6]
    print(f"Using 6 CSE subjects: {[s.name for s in cse_subjects]}")
    
    default_session = Session.objects.first()
    default_staff = Staff.objects.first()
    
    created = 0
    
    for student in cse_students:
        print(f"Processing {student.admin.first_name} {student.admin.last_name} ({student.usn or 'No USN'})")
        
        for subject in cse_subjects:
            # Internal marks (25 max typical)
            internal, _ = Mark.objects.get_or_create(
                student=student,
                subject=subject,
                exam_type='Internal',
                semester=1,
                session=default_session,
                defaults={
                    'marks_obtained': round(random.uniform(15, 25), 1),
                    'max_marks': 25.0,
                    'entered_by': default_staff
                }
            )
            
            # External marks (75 max typical)
            external, _ = Mark.objects.get_or_create(
                student=student,
                subject=subject,
                exam_type='External',
                semester=1,
                session=default_session,
                defaults={
                    'marks_obtained': round(random.uniform(40, 75), 1),
                    'max_marks': 75.0,
                    'entered_by': default_staff
                }
            )
            
            if internal.pk == created or external.pk == created:  # Simplified count
                created += 1
        
        print("  ✓ Internal + External marks for 6 subjects\n")
    
    print(f"=== CSE MARKS Generated! ===")
    print(f"Created/Updated: {created} Mark records")

if __name__ == '__main__':
    generate_cse_marks()

