import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from PIL import Image, ImageDraw, ImageFont
import random
from main_app.models import CustomUser, Student, Staff

# Create avatars directory
AVATARS_DIR = os.path.join('media', 'avatars')
os.makedirs(AVATARS_DIR, exist_ok=True)

# Color palettes for students and faculty
STUDENT_COLORS = [
    '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7',
    '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9',
    '#F8C471', '#82E0AA', '#F1948A', '#85C1E9', '#D7BDE2'
]

FACULTY_COLORS = [
    '#2C3E50', '#8E44AD', '#C0392B', '#16A085', '#D35400',
    '#27AE60', '#2980B9', '#8E44AD', '#2E4053', '#1A5276'
]

def get_initials(first_name, last_name):
    initials = ''
    if first_name:
        initials += first_name[0].upper()
    if last_name:
        initials += last_name[0].upper()
    if not initials:
        initials = 'U'
    return initials

def generate_avatar(filename, initials, bg_color, size=200):
    img = Image.new('RGB', (size, size), bg_color)
    draw = ImageDraw.Draw(img)
    
    # Try to use a font, fallback to default
    try:
        font = ImageFont.truetype("arial.ttf", size=80)
    except:
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size=80)
        except:
            font = ImageFont.load_default()
    
    # Calculate text position to center it
    bbox = draw.textbbox((0, 0), initials, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = (size - text_width) / 2
    y = (size - text_height) / 2 - 10
    
    draw.text((x, y), initials, fill='white', font=font)
    img.save(filename)
    return filename

print("=== Generating Student Avatars ===")
students = Student.objects.select_related('admin').all()
for i, student in enumerate(students):
    user = student.admin
    initials = get_initials(user.first_name, user.last_name)
    color = STUDENT_COLORS[i % len(STUDENT_COLORS)]
    filename = f"avatar_student_{user.id}.png"
    filepath = os.path.join(AVATARS_DIR, filename)
    generate_avatar(filepath, initials, color)
    user.profile_pic = f"avatars/{filename}"
    user.save()
    print(f"  {user.first_name} {user.last_name}: {initials} -> {color}")

print(f"\nGenerated {len(students)} student avatars")

print("\n=== Generating Faculty Avatars ===")
staff_members = Staff.objects.select_related('admin').all()
for i, staff in enumerate(staff_members):
    user = staff.admin
    initials = get_initials(user.first_name, user.last_name)
    color = FACULTY_COLORS[i % len(FACULTY_COLORS)]
    filename = f"avatar_staff_{user.id}.png"
    filepath = os.path.join(AVATARS_DIR, filename)
    generate_avatar(filepath, initials, color)
    user.profile_pic = f"avatars/{filename}"
    user.save()
    print(f"  {user.first_name} {user.last_name}: {initials} -> {color}")

print(f"\nGenerated {len(staff_members)} faculty avatars")
print(f"\nAll avatars saved to: {AVATARS_DIR}/")
print("Done!")

