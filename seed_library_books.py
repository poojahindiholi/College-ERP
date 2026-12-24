import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_management_system.settings')
import django
django.setup()

from main_app.models import Book, Course, Subject

# Sample library books with complete data
SAMPLE_BOOKS = [
    # CSE Books
    {
        "name": "Introduction to Algorithms",
        "author": "Thomas H. Cormen",
        "isbn": 9780262033848,
        "category": "Computer Science",
        "course_name": "CSE",
        "subject_name": "Algorithms (CSE)",
        "total_copies": 5,
    },
    {
        "name": "Operating System Concepts",
        "author": "Abraham Silberschatz",
        "isbn": 9781118063330,
        "category": "Computer Science",
        "course_name": "CSE",
        "subject_name": "Operating Systems (CSE)",
        "total_copies": 4,
    },
    {
        "name": "Database System Concepts",
        "author": "Abraham Silberschatz",
        "isbn": 9780073523323,
        "category": "Computer Science",
        "course_name": "CSE",
        "subject_name": "Database Management Systems (CSE)",
        "total_copies": 6,
    },
    {
        "name": "Computer Networking: A Top-Down Approach",
        "author": "James F. Kurose",
        "isbn": 9780133594140,
        "category": "Computer Science",
        "course_name": "CSE",
        "subject_name": "Computer Networks (CSE)",
        "total_copies": 4,
    },
    {
        "name": "Clean Code: A Handbook of Agile Software Craftsmanship",
        "author": "Robert C. Martin",
        "isbn": 9780132350884,
        "category": "Software Engineering",
        "course_name": "CSE",
        "subject_name": "Software Engineering (CSE)",
        "total_copies": 3,
    },
    {
        "name": "Artificial Intelligence: A Modern Approach",
        "author": "Stuart Russell",
        "isbn": 9780136042594,
        "category": "Computer Science",
        "course_name": "CSE",
        "subject_name": "Artificial Intelligence (CSE)",
        "total_copies": 5,
    },
    {
        "name": "Hands-On Machine Learning with Scikit-Learn",
        "author": "Aurélien Géron",
        "isbn": 9781492032649,
        "category": "Data Science",
        "course_name": "CSE",
        "subject_name": "Machine Learning (CSE)",
        "total_copies": 3,
    },
    # BCA Books
    {
        "name": "Programming in ANSI C",
        "author": "E. Balagurusamy",
        "isbn": 9780070534773,
        "category": "Programming",
        "course_name": "BCA",
        "subject_name": "C Programming",
        "total_copies": 7,
    },
    {
        "name": "Object Oriented Programming with C++",
        "author": "E. Balagurusamy",
        "isbn": 9780070534766,
        "category": "Programming",
        "course_name": "BCA",
        "subject_name": "Object Oriented Programming",
        "total_copies": 5,
    },
    {
        "name": "Python Programming for Beginners",
        "author": "Jason Cannon",
        "isbn": 9781511412749,
        "category": "Programming",
        "course_name": "BCA",
        "subject_name": "Python Programming",
        "total_copies": 6,
    },
    {
        "name": "HTML and CSS: Design and Build Websites",
        "author": "Jon Duckett",
        "isbn": 9781118008189,
        "category": "Web Development",
        "course_name": "BCA",
        "subject_name": "Web Technology",
        "total_copies": 4,
    },
    {
        "name": "Operating System Principles",
        "author": "Galvin, Gagne",
        "isbn": 9780471694663,
        "category": "Computer Science",
        "course_name": "BCA",
        "subject_name": "Operating Systems",
        "total_copies": 4,
    },
    # BBA Books
    {
        "name": "Principles of Management",
        "author": "Harold Koontz",
        "isbn": 9780070145603,
        "category": "Management",
        "course_name": "BBA",
        "subject_name": "Principles of Management",
        "total_copies": 6,
    },
    {
        "name": "Marketing Management",
        "author": "Philip Kotler",
        "isbn": 9780135887157,
        "category": "Marketing",
        "course_name": "BBA",
        "subject_name": "Marketing Management",
        "total_copies": 5,
    },
    {
        "name": "Financial Management",
        "author": "I.M. Pandey",
        "isbn": 9789325966158,
        "category": "Finance",
        "course_name": "BBA",
        "subject_name": "Corporate Finance",
        "total_copies": 4,
    },
    {
        "name": "Organizational Behavior",
        "author": "Stephen P. Robbins",
        "isbn": 9780133507645,
        "category": "Management",
        "course_name": "BBA",
        "subject_name": "Organizational Behavior",
        "total_copies": 5,
    },
    {
        "name": "Business Statistics",
        "author": "S.P. Gupta",
        "isbn": 9788180541822,
        "category": "Statistics",
        "course_name": "BBA",
        "subject_name": "Business Statistics",
        "total_copies": 6,
    },
    # MECH Books
    {
        "name": "Engineering Mechanics: Statics & Dynamics",
        "author": "R.C. Hibbeler",
        "isbn": 9780133918922,
        "category": "Mechanical Engineering",
        "course_name": "MECH",
        "subject_name": "Engineering Mechanics",
        "total_copies": 5,
    },
    {
        "name": "Thermodynamics: An Engineering Approach",
        "author": "Yunus A. Cengel",
        "isbn": 9780073398173,
        "category": "Mechanical Engineering",
        "course_name": "MECH",
        "subject_name": "Thermodynamics",
        "total_copies": 4,
    },
    {
        "name": "Fluid Mechanics",
        "author": "Frank M. White",
        "isbn": 9780073398272,
        "category": "Mechanical Engineering",
        "course_name": "MECH",
        "subject_name": "Fluid Mechanics",
        "total_copies": 5,
    },
    {
        "name": "Shigley's Mechanical Engineering Design",
        "author": "Richard G. Budynas",
        "isbn": 9780073398203,
        "category": "Mechanical Engineering",
        "course_name": "MECH",
        "subject_name": "Machine Design",
        "total_copies": 4,
    },
    {
        "name": "Introduction to Robotics",
        "author": "John J. Craig",
        "isbn": 9780201543612,
        "category": "Robotics",
        "course_name": "MECH",
        "subject_name": "Robotics",
        "total_copies": 3,
    },
]


def main():
    print("=== Seeding Library Books ===\n")
    added = 0
    skipped = 0

    for book_data in SAMPLE_BOOKS:
        course_name = book_data.pop("course_name")
        subject_name = book_data.pop("subject_name")

        try:
            course = Course.objects.get(name=course_name)
            subject = Subject.objects.filter(course=course, name=subject_name).first()
            if not subject:
                # Try to find any subject for this course
                subject = Subject.objects.filter(course=course).first()
                if not subject:
                    print(f"  ⚠ No subject found for course {course_name}, using None")

            # Check if book already exists by ISBN
            if Book.objects.filter(isbn=book_data["isbn"]).exists():
                print(f"  ⚠ Skipped (already exists): {book_data['name']}")
                skipped += 1
                continue

            book = Book.objects.create(
                name=book_data["name"],
                author=book_data["author"],
                isbn=book_data["isbn"],
                category=book_data["category"],
                course=course,
                subject=subject,
                total_copies=book_data["total_copies"],
                available_copies=book_data["total_copies"],
            )
            print(f"  ✓ Added: {book.name} [{course_name}]")
            added += 1

        except Course.DoesNotExist:
            print(f"  ✗ Course '{course_name}' not found for: {book_data['name']}")
            skipped += 1
        except Exception as e:
            print(f"  ✗ Error adding '{book_data['name']}': {e}")
            skipped += 1

    print(f"\n=== Summary ===")
    print(f"  Added:   {added} books")
    print(f"  Skipped: {skipped} books")
    print(f"  Total in DB: {Book.objects.count()} books")
    print("\nDone! Run the server and visit the Library page to see the books.")


if __name__ == "__main__":
    main()

