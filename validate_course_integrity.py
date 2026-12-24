"""
Script to validate and fix course integrity in the database.

This ensures:
1. Each student is assigned to exactly one course
2. Each subject belongs to exactly one course
3. Students can only be enrolled in subjects from their own course
4. Staff can only teach subjects in their own course
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
django.setup()

from main_app.models import Student, Subject, Staff, Course

def validate_students():
    """Validate that students only have subjects from their course."""
    print("=" * 60)
    print("VALIDATING STUDENT-SUBJECT COURSE ALIGNMENT")
    print("=" * 60)

    issues_found = 0
    issues_fixed = 0

    students = Student.objects.select_related('course').prefetch_related('subjects')

    for student in students:
        if not student.course:
            print(f"⚠️  Student '{student.admin.first_name} {student.admin.last_name}' has NO course assigned!")
            issues_found += 1
            continue

        # Find subjects that don't belong to the student's course
        invalid_subjects = student.subjects.exclude(course=student.course)

        if invalid_subjects.exists():
            issues_found += 1
            print(f"\n❌ Student: {student.admin.first_name} {student.admin.last_name} (Course: {student.course.name})")
            for subject in invalid_subjects:
                print(f"   - Invalid subject: '{subject.name}' (Course: {subject.course.name})")
                # Remove the invalid subject enrollment
                student.subjects.remove(subject)
                issues_fixed += 1
            print(f"   ✅ Fixed: Removed {invalid_subjects.count()} invalid subject(s)")

    if issues_found == 0:
        print("✅ All students have valid subject enrollments!")
    else:
        print(f"\n🔧 Total issues found: {issues_found}")
        print(f"🔧 Total enrollments fixed: {issues_fixed}")

    return issues_found, issues_fixed


def validate_subjects():
    """Validate that subjects only have staff from the same course."""
    print("\n" + "=" * 60)
    print("VALIDATING SUBJECT-STAFF COURSE ALIGNMENT")
    print("=" * 60)

    issues_found = 0

    subjects = Subject.objects.select_related('course', 'staff', 'staff__course')

    for subject in subjects:
        if not subject.course:
            print(f"⚠️  Subject '{subject.name}' has NO course assigned!")
            issues_found += 1
            continue

        if not subject.staff:
            print(f"⚠️  Subject '{subject.name}' has NO staff assigned!")
            issues_found += 1
            continue

        if subject.staff.course != subject.course:
            issues_found += 1
            print(f"\n❌ Subject: '{subject.name}' (Course: {subject.course.name})")
            print(f"   - Staff: {subject.staff.admin.first_name} {subject.staff.admin.last_name} (Course: {subject.staff.course.name})")
            print(f"   ⚠️  Manual fix required: Reassign staff or subject course")

    if issues_found == 0:
        print("✅ All subjects have valid staff assignments!")
    else:
        print(f"\n🔧 Total issues found: {issues_found}")

    return issues_found


def print_summary():
    """Print a summary of course assignments."""
    print("\n" + "=" * 60)
    print("COURSE ASSIGNMENT SUMMARY")
    print("=" * 60)

    courses = Course.objects.all()
    for course in courses:
        student_count = Student.objects.filter(course=course).count()
        subject_count = Subject.objects.filter(course=course).count()
        staff_count = Staff.objects.filter(course=course).count()

        print(f"\n📚 Course: {course.name}")
        print(f"   - Students: {student_count}")
        print(f"   - Subjects: {subject_count}")
        print(f"   - Staff: {staff_count}")

    # Show students without courses
    students_no_course = Student.objects.filter(course__isnull=True).count()
    if students_no_course > 0:
        print(f"\n⚠️  Students without course: {students_no_course}")

    # Show subjects without courses
    subjects_no_course = Subject.objects.filter(course__isnull=True).count()
    if subjects_no_course > 0:
        print(f"⚠️  Subjects without course: {subjects_no_course}")


if __name__ == '__main__':
    print("\n🔍 COURSE INTEGRITY VALIDATION\n")

    student_issues, fixed = validate_students()
    subject_issues = validate_subjects()
    print_summary()

    print("\n" + "=" * 60)
    if student_issues == 0 and subject_issues == 0:
        print("✅ ALL VALIDATIONS PASSED - Data integrity is good!")
    else:
        print(f"⚠️  VALIDATION COMPLETE - {fixed} enrollment(s) auto-fixed.")
        if subject_issues > 0:
            print(f"   {subject_issues} subject(s) need manual review.")
    print("=" * 60)

