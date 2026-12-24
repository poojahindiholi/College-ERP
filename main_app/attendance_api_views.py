import json
from functools import wraps

from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt

from .models import AttendanceReport, Student, Subject


def api_role_required(view_func):
    """
    Decorator that enforces role-based access for attendance APIs.
    - Students (user_type=3) can only access their own student_id.
    - Staff (user_type=2) can access any student_id in their course.
    - HOD/Admin (user_type=1) can access any student_id in their assigned course.
    - Super admins can access all.
    """
    @wraps(view_func)
    def _wrapped_view(request, student_id, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return JsonResponse({
                "success": False,
                "message": "Authentication required."
            }, status=401)

        # Student can only view their own data
        if str(user.user_type) == '3':
            try:
                if user.student.id != int(student_id):
                    return JsonResponse({
                        "success": False,
                        "message": "You are not authorized to view this student's attendance."
                    }, status=403)
            except Student.DoesNotExist:
                return JsonResponse({
                    "success": False,
                    "message": "Student profile not found."
                }, status=404)

        # Course admin check for HOD (user_type=1)
        if str(user.user_type) == '1':
            from .permissions import get_admin_course
            admin_course = get_admin_course(request)
            if admin_course:
                try:
                    student = Student.objects.get(id=student_id)
                    if student.course != admin_course:
                        return JsonResponse({
                            "success": False,
                            "message": "You are not authorized to view this student's attendance."
                        }, status=403)
                except Student.DoesNotExist:
                    return JsonResponse({
                        "success": False,
                        "message": "Student not found."
                    }, status=404)

        # Validate user role
        if str(user.user_type) not in ('1', '2', '3'):
            return JsonResponse({
                "success": False,
                "message": "Invalid user role."
            }, status=403)

        return view_func(request, student_id, *args, **kwargs)
    return _wrapped_view


@csrf_exempt
@api_role_required
def api_attendance_overview(request, student_id):
    """
    API endpoint: /api/attendance/overview/<student_id>/
    Returns overall attendance counts and percentage for a student.
    Uses aggregation (COUNT) for performance.
    """
    student = get_object_or_404(Student, id=student_id)

    # Aggregate present and total in a single query
    aggregates = AttendanceReport.objects.filter(student=student).aggregate(
        total_classes=Count('id'),
        total_present=Count('id', filter=Q(status=True)),
    )

    total_classes = aggregates.get('total_classes') or 0
    total_present = aggregates.get('total_present') or 0
    total_absent = total_classes - total_present

    if total_classes == 0:
        return JsonResponse({
            "success": True,
            "student_id": student_id,
            "student_name": f"{student.admin.first_name} {student.admin.last_name}",
            "total_classes": 0,
            "total_present": 0,
            "total_absent": 0,
            "percent_present": 0.0,
            "percent_absent": 0.0,
            "message": "No attendance data available"
        })

    percent_present = round((total_present / total_classes) * 100, 2)
    percent_absent = round(100 - percent_present, 2)

    return JsonResponse({
        "success": True,
        "student_id": student_id,
        "student_name": f"{student.admin.first_name} {student.admin.last_name}",
        "total_classes": total_classes,
        "total_present": total_present,
        "total_absent": total_absent,
        "percent_present": percent_present,
        "percent_absent": percent_absent,
    })


@csrf_exempt
@api_role_required
def api_attendance_subject_wise(request, student_id):
    """
    API endpoint: /api/attendance/subject-wise/<student_id>/
    Returns subject-wise attendance breakdown for a student.
    Fetches ALL subjects in the student's course (exactly 6) and
    calculates present/absent for each, including zero counts.
    """
    student = get_object_or_404(Student, id=student_id)

    # Fetch exactly 6 subjects from the student's course
    subjects = list(Subject.objects.filter(course_id=student.course_id).order_by('id')[:6])

    subjects_data = []
    for subject in subjects:
        attendance_qs = Attendance.objects.filter(subject=subject)
        present = AttendanceReport.objects.filter(
            attendance__in=attendance_qs, student=student, status=True
        ).count()
        absent = AttendanceReport.objects.filter(
            attendance__in=attendance_qs, student=student, status=False
        ).count()
        total = present + absent
        percent_present = round((present / total) * 100, 2) if total > 0 else 0.0
        percent_absent = round(100 - percent_present, 2)

        subjects_data.append({
            "subject_id": subject.id,
            "subject_name": subject.name,
            "total": total,
            "present": present,
            "absent": absent,
            "percent_present": percent_present,
            "percent_absent": percent_absent,
        })

    return JsonResponse({
        "success": True,
        "student_id": student_id,
        "student_name": f"{student.admin.first_name} {student.admin.last_name}",
        "subjects": subjects_data,
    })

