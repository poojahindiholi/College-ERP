import os
import random
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
django.setup()

from main_app.models import Student, StudentResult, Subject, Course, Staff

# Course -> Subjects mapping (exactly 5 subjects per course)
COURSE_SUBJECTS = {
    'BCA': [
        'Programming in C',
        'Data Structures',
        'DBMS',
        'Computer Networks',
        'Mathematics',
    ],
    'BBA': [
        'Management Principles',
        'Marketing',
        'Finance',
        'Business Law',
        'Economics',
    ],
}


def get_or_create_subject(name, course, staff):
    """Get or create a Subject for the given course."""
    subject, created = Subject.objects.get_or_create(
        name=name,
        course=course,
        defaults={'staff': staff}
    )
    return subject


def generate_marks():
    """Generate realistic random test (0-30) and exam (0-70) marks."""
    test = round(random.uniform(5, 30), 1)
    exam = round(random.uniform(15, 70), 1)
    total = round(test + exam, 1)
    return test, exam, total


def calculate_grade_and_sgpa(total):
    """Calculate grade and SGPA based on total marks (out of 100)."""
    if total >= 90:
        return 'A+', 10.0
    elif total >= 80:
        return 'A', 9.0
    elif total >= 70:
        return 'B', 8.0
    elif total >= 60:
        return 'C', 7.0
    elif total >= 50:
        return 'D', 6.0
    elif total >= 40:
        return 'E', 5.0
    else:
        return 'F', 0.0


def main():
    print("=== Generating Student Results ===\n")

    students = Student.objects.select_related('course', 'admin').all()
    if not students:
        print("No students found. Please run populate_data.py first.")
        return

    # Get a default staff member for subject creation
    default_staff = Staff.objects.first()
    if not default_staff:
        print("No staff found. Please run populate_data.py first.")
        return

    total_created = 0
    total_updated = 0

    for student in students:
        course_name = student.course.name if student.course else None
        if not course_name or course_name not in COURSE_SUBJECTS:
            print(f"Skipping student {student.admin.first_name} {student.admin.last_name} - course '{course_name}' not in mapping.")
            continue

        subject_names = COURSE_SUBJECTS[course_name]
        print(f"Processing: {student.admin.first_name} {student.admin.last_name} ({course_name})")

        # Ensure student is enrolled in these subjects
        subjects_to_enroll = []
        for subj_name in subject_names:
            subject = get_or_create_subject(subj_name, student.course, default_staff)
            subjects_to_enroll.append(subject)

        # Enroll student in subjects if not already
        current_subjects = set(student.subjects.all())
        for subj in subjects_to_enroll:
            if subj not in current_subjects:
                student.subjects.add(subj)

        # Generate results for each subject
        for subject in subjects_to_enroll:
            test, exam, total = generate_marks()
            grade, sgpa = calculate_grade_and_sgpa(total)

            result, created = StudentResult.objects.update_or_create(
                student=student,
                subject=subject,
                defaults={
                    'test': test,
                    'exam': exam,
                    'grade': grade,
                    'sgpa': sgpa,
                }
            )
            if created:
                total_created += 1
            else:
                total_updated += 1

        print(f"  -> {len(subjects_to_enroll)} subjects processed.")

    print(f"\n=== Done! ===")
    print(f"Results created: {total_created}")
    print(f"Results updated: {total_updated}")
    print(f"Total records:   {total_created + total_updated}")


if __name__ == '__main__':
    main()

