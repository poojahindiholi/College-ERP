import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Course, Subject, Staff, Student

# Define courses and their subjects
COURSE_SUBJECTS = {
    'CSE': [
        'Data Structures', 'Algorithms', 'Operating Systems', 'Database Management Systems',
        'Computer Networks', 'Software Engineering', 'Web Programming', 'Machine Learning',
        'Artificial Intelligence', 'Cyber Security', 'Cloud Computing', 'Mobile App Development',
        'Compiler Design', 'Computer Architecture', 'Distributed Systems', 'Big Data Analytics'
    ],
    'BCA': [
        'Programming in C', 'Object Oriented Programming', 'Data Structures',
        'Database Management Systems', 'Computer Networks', 'Web Technology',
        'Software Engineering', 'Python Programming', 'Java Programming', 'Operating Systems',
        'Digital Electronics', 'Mathematics for Computing', 'Mobile Computing', 'Cloud Computing'
    ],
    'BBA': [
        'Principles of Management', 'Business Economics', 'Financial Accounting',
        'Marketing Management', 'Human Resource Management', 'Business Law',
        'Organizational Behavior', 'Business Statistics', 'Operations Management',
        'Strategic Management', 'Entrepreneurship', 'International Business',
        'Corporate Finance', 'Consumer Behavior', 'Supply Chain Management'
    ],
    'MECH': [
        'Engineering Mechanics', 'Thermodynamics', 'Fluid Mechanics',
        'Strength of Materials', 'Manufacturing Processes', 'Machine Design',
        'Heat Transfer', 'Internal Combustion Engines', 'Robotics',
        'Automobile Engineering', 'CAD/CAM', 'Industrial Engineering',
        'Mechatronics', 'Composite Materials', 'Renewable Energy Systems'
    ],
}

print("=== Adding Subjects ===")
for course_name, subjects in COURSE_SUBJECTS.items():
    course, created = Course.objects.get_or_create(name=course_name)
    if created:
        print(f"Created course: {course_name}")
    else:
        print(f"Using existing course: {course_name}")

    # Get staff for this course (or any staff if none assigned)
    staff_members = list(Staff.objects.filter(course=course))
    if not staff_members:
        staff_members = list(Staff.objects.all())

    for subject_name in subjects:
        if staff_members:
            staff = staff_members[0]  # Assign to first available staff
            subject, created = Subject.objects.get_or_create(
                name=f"{subject_name} ({course_name})",
                defaults={'staff': staff, 'course': course}
            )
            if created:
                print(f"  Created subject: {subject_name} ({course_name})")
        else:
            print(f"  WARNING: No staff available for {subject_name}")

print(f"\nTotal subjects in DB: {Subject.objects.count()}")

# Assign students to different courses evenly
print("\n=== Assigning Students to Courses ===")
courses = list(Course.objects.all())
students = list(Student.objects.all())

if courses and students:
    for i, student in enumerate(students):
        course = courses[i % len(courses)]
        student.course = course
        student.save()
        print(f"Assigned {student.admin.first_name} {student.admin.last_name} to {course.name}")

print(f"\nStudent distribution:")
for course in courses:
    count = Student.objects.filter(course=course).count()
    print(f"  {course.name}: {count} students")

print("\n=== Done! ===")

