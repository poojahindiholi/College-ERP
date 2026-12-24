import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Subject, Staff

staff_members = list(Staff.objects.all())
subjects = list(Subject.objects.all())

print(f"Total Staff: {len(staff_members)}")
print(f"Total Subjects: {len(subjects)}")

if not staff_members:
    print("ERROR: No staff found!")
    exit(1)

# First pass: ensure each staff gets at least 2 subjects
subject_idx = 0
for staff in staff_members:
    count = 0
    while count < 2 and subject_idx < len(subjects):
        subjects[subject_idx].staff = staff
        subjects[subject_idx].save()
        print(f"Assigned '{subjects[subject_idx].name}' to {staff.admin.first_name} {staff.admin.last_name}")
        count += 1
        subject_idx += 1

# Second pass: distribute remaining subjects round-robin
staff_idx = 0
while subject_idx < len(subjects):
    subjects[subject_idx].staff = staff_members[staff_idx % len(staff_members)]
    subjects[subject_idx].save()
    print(f"Assigned '{subjects[subject_idx].name}' to {staff_members[staff_idx % len(staff_members)].admin.first_name} {staff_members[staff_idx % len(staff_members)].admin.last_name}")
    subject_idx += 1
    staff_idx += 1

# Verify
print("\n=== Verification ===")
for staff in staff_members:
    subj_count = Subject.objects.filter(staff=staff).count()
    print(f"{staff.admin.first_name} {staff.admin.last_name}: {subj_count} subjects")
    if subj_count < 2:
        print(f"  WARNING: {staff.admin.first_name} has fewer than 2 subjects!")

print("\nDone!")

