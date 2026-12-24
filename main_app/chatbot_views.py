import json
from decimal import Decimal
from functools import wraps

from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt

from .models import AttendanceReport, Exam, Mark, Student, StudentResult


def student_required(view_func):
    """
    Decorator that ensures only authenticated students (user_type='3')
    can access the chatbot endpoint.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return JsonResponse({
                "success": False,
                "message": "Authentication required. Please log in."
            }, status=401)

        if str(user.user_type) != '3':
            return JsonResponse({
                "success": False,
                "message": "Access denied. Only students can use the chatbot."
            }, status=403)

        try:
            student = user.student
        except Student.DoesNotExist:
            return JsonResponse({
                "success": False,
                "message": "Student profile not found."
            }, status=404)

        return view_func(request, student, *args, **kwargs)
    return _wrapped_view


def _get_attendance_response(student):
    """Fetch and format attendance data for the student."""
    aggregates = AttendanceReport.objects.filter(student=student).aggregate(
        total_classes=Count('id'),
        total_present=Count('id', filter=Q(status=True)),
    )
    total_classes = aggregates.get('total_classes') or 0
    total_present = aggregates.get('total_present') or 0
    total_absent = total_classes - total_present

    if total_classes == 0:
        return (
            "📊 **Attendance Summary**\n\n"
            "No attendance records found yet.\n"
            "Your attendance will appear once faculty marks it."
        )

    percent_present = round((total_present / total_classes) * 100, 2)
    percent_absent = round(100 - percent_present, 2)

    # Subject-wise breakdown
    subject_stats = (
        AttendanceReport.objects
        .filter(student=student)
        .values('attendance__subject__name')
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status=True)),
        )
        .order_by('attendance__subject__name')
    )

    lines = [
        "📊 **Attendance Summary**",
        "",
        f"• Total Classes: {total_classes}",
        f"• Present: {total_present} ({percent_present}%)",
        f"• Absent: {total_absent} ({percent_absent}%)",
        "",
        "📚 **Subject-wise Breakdown:**",
    ]

    for stat in subject_stats:
        sub_total = stat['total'] or 0
        sub_present = stat['present'] or 0
        sub_pct = round((sub_present / sub_total) * 100, 1) if sub_total > 0 else 0
        lines.append(f"  • {stat['attendance__subject__name']}: {sub_present}/{sub_total} ({sub_pct}%)")

    return "\n".join(lines)


def _get_marks_response(student):
    """Fetch and format marks data for the student."""
    marks = Mark.objects.filter(student=student).select_related('subject')
    if not marks.exists():
        return (
            "📝 **Marks Summary**\n\n"
            "No marks have been entered yet.\n"
            "Please check back after your exams."
        )

    # Use same 6 course subjects as student_view_result - course-specific only
    course_subjects = list(Subject.objects.filter(course=student.course).order_by('id')[:6])
    
    if not course_subjects:
        return "📝 **Marks Summary**\\nNo subjects for your course yet."
    
    lines = ["📝 **Your Course Marks** (" + student.course.name + ")", ""]
    
    for subject in course_subjects:
        # Try StudentResult first, then Mark aggregate
        result = StudentResult.objects.filter(student=student, subject=subject).first()
        if result and result.test + result.exam > 0:
            total = round(result.test + result.exam, 1)
        else:
            # Aggregate Marks (Internal+External)
            internal_marks = Mark.objects.filter(student=student, subject=subject, exam_type='Internal').aggregate(s=Sum('marks_obtained'))['s'] or 0
            external_marks = Mark.objects.filter(student=student, subject=subject, exam_type='External').aggregate(s=Sum('marks_obtained'))['s'] or 0
            total = round(float(internal_marks + external_marks), 1)
        
        # Exact grade logic
        if total >= 90:
            grade = 'A+'
        elif total >= 80:
            grade = 'A'
        elif total >= 70:
            grade = 'B'
        elif total >= 60:
            grade = 'C'
        elif total >= 50:
            grade = 'D'
        else:
            grade = 'F'
        
        status = 'Pass' if total >= 50 else 'Fail'
        
        lines.append(f"📘 {subject.name}: **{total:.1f} ({grade})** – {status}")
    
    if all(total == 0 for total in [line.split(': ')[1].split()[0] for line in lines if ':' in line]):
        lines.append("\\n💡 *Marks not entered yet for your subjects.*")

        lines.append(f"📘 **{subject.name}**")
        for mark in subject_marks:
            lines.append(
                f"  • {mark.exam_type}: {mark.marks_obtained}/{mark.max_marks} "
                f"({mark.percentage()}%) - Grade: {mark.grade()}"
            )
        lines.append("")

    return "\n".join(lines)


def _get_cgpa_response(student):
    """Calculate and format CGPA for the student."""
    marks = Mark.objects.filter(student=student).select_related('subject')
    subjects = student.subjects.all()

    if not marks.exists():
        return (
            "🏆 **CGPA Summary**\n\n"
            "No marks available yet to calculate CGPA.\n"
            "Please check back after your exams."
        )

    subject_results = []
    for subject in subjects:
        subject_marks = marks.filter(subject=subject)
        total_obtained = Decimal('0')
        total_max = Decimal('0')

        for mark in subject_marks:
            total_obtained += mark.marks_obtained
            total_max += mark.max_marks

        if total_max > 0:
            percentage = round((float(total_obtained) / float(total_max)) * 100, 2)
            if percentage >= 90:
                grade_point = 10.0
            elif percentage >= 80:
                grade_point = 9.0
            elif percentage >= 70:
                grade_point = 8.0
            elif percentage >= 60:
                grade_point = 7.0
            elif percentage >= 50:
                grade_point = 6.0
            elif percentage >= 40:
                grade_point = 5.0
            else:
                grade_point = 0.0
            subject_results.append(grade_point)

    if not subject_results:
        return (
            "🏆 **CGPA Summary**\n\n"
            "No complete subject results found to calculate CGPA."
        )

    cgpa = round(sum(subject_results) / len(subject_results), 2)

    lines = [
        "🏆 **CGPA Summary**",
        "",
        f"• Your CGPA: **{cgpa}**",
        f"• Total Subjects Evaluated: {len(subject_results)}",
        "",
        "💡 *CGPA is calculated based on your Internal, External, and Assignment marks.*",
    ]
    return "\n".join(lines)


def _get_exam_response(student):
    """Fetch and format exam schedule for the student."""
    exams = Exam.objects.filter(
        subject__in=student.subjects.all(),
        session=student.session
    ).order_by('date', 'time')

    if not exams.exists():
        return (
            "📅 **Exam Schedule**\n\n"
            "No exams have been scheduled yet.\n"
            "Check back later for updates."
        )

    lines = ["📅 **Your Exam Schedule**", ""]
    for exam in exams:
        lines.append(
            f"📝 **{exam.name}**\n"
            f"  • Subject: {exam.subject.name}\n"
            f"  • Date: {exam.date}\n"
            f"  • Time: {exam.time}\n"
            f"  • Duration: {exam.duration}\n"
            f"  • Room: {exam.room}"
        )
        lines.append("")

    return "\n".join(lines)


def _get_timetable_response(student):
    """Fetch and format timetable (same as exam schedule)."""
    response = _get_exam_response(student)
    # Replace header only
    return response.replace("📅 **Your Exam Schedule**", "📅 **Your Timetable**")


def _get_help_response():
    """Return help message with supported queries."""
    return (
        "🤖 **Student Support Chatbot**\n\n"
        "Here are the things I can help you with:\n\n"
        "📊 **Attendance**\n"
        "  Ask: \"What is my attendance?\" or \"Show attendance\"\n\n"
        "📝 **Marks**\n"
        "  Ask: \"What are my marks?\" or \"Show my marks\"\n\n"
        "🏆 **CGPA**\n"
        "  Ask: \"What is my CGPA?\" or \"Show CGPA\"\n\n"
        "📅 **Exam Schedule**\n"
        "  Ask: \"When is my exam?\" or \"Show exam schedule\"\n\n"
        "📅 **Timetable**\n"
        "  Ask: \"Show my timetable\" or \"What is my timetable?\"\n\n"
        "💡 **Tip:** Just type keywords like *attendance*, *marks*, *CGPA*, *exam*, or *timetable*!"
    )


def _get_fallback_response():
    """Return fallback response for unrecognized queries."""
    return (
        "🤖 I'm sorry, I didn't understand that.\n\n"
        "You can ask me about:\n"
        "• Your attendance\n"
        "• Your marks\n"
        "• Your CGPA\n"
        "• Exam schedule\n"
        "• Your timetable\n\n"
        "Type **help** to see all supported queries."
    )


def _process_query(query, student):
    """
    Process the user's natural language query and return an appropriate response.
    Uses simple keyword matching.
    """
    query_lower = query.lower().strip()

    # Help / greeting
    if any(k in query_lower for k in ['help', 'hello', 'hi', 'hey', 'what can you do']):
        return _get_help_response()

    # Attendance queries
    if any(k in query_lower for k in ['attendance', 'present', 'absent']):
        return _get_attendance_response(student)

    # CGPA queries
    if any(k in query_lower for k in ['cgpa', 'gpa', 'grade point']):
        return _get_cgpa_response(student)

    # Marks queries (before exam to catch "marks" before "exam" keywords)
    if any(k in query_lower for k in ['marks', 'mark', 'score', 'result', 'grades', 'grading']):
        return _get_marks_response(student)

    # Exam queries
    if any(k in query_lower for k in ['exam', 'test', 'midterm', 'final']):
        return _get_exam_response(student)

    # Timetable queries
    if any(k in query_lower for k in ['timetable', 'time table', 'schedule', 'routine']):
        return _get_timetable_response(student)

    # Default fallback with debug info
    return (
        f"🤖 I'm sorry, I didn't understand that.\n\n"
        f"Received: '{query}'\n\n"
        f"You can ask me about:\n"
        f"• Your attendance\n"
        f"• Your marks\n"
        f"• Your CGPA\n"
        f"• Exam schedule\n"
        f"• Your timetable\n\n"
        f"Type **help** to see all supported queries."
    )


@csrf_exempt
@student_required
def chatbot_query(request, student):
    """
    API endpoint: /api/chatbot/
    Accepts POST with 'query' parameter.
    Returns JSON with 'response' containing the bot's reply.
    """
    if request.method != 'POST':
        return JsonResponse({
            "success": False,
            "message": "Only POST requests are allowed."
        }, status=405)

    query = ''

    # Try parsing JSON body first (for AJAX requests with application/json)
    if request.content_type == 'application/json' or request.body:
        try:
            body_unicode = request.body.decode('utf-8')
            if body_unicode:
                data = json.loads(body_unicode)
                query = data.get('query', '') or data.get('message', '')
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            pass

    # Fallback to POST data (for form submissions)
    if not query:
        query = request.POST.get('query', '') or request.POST.get('message', '')

    query = query.strip()

    if not query:
        return JsonResponse({
            "success": False,
            "message": "Please provide a query."
        }, status=400)

    response_text = _process_query(query, student)

    return JsonResponse({
        "success": True,
        "query": query,
        "response": response_text,
        "student_id": student.id,
        "student_name": f"{student.admin.first_name} {student.admin.last_name}"
    })

