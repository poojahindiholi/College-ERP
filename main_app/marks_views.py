import json
import io
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.db.models import Avg, Sum, Count
from django.views.decorators.csrf import csrf_exempt

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.units import inch

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

from .models import Mark, Student, Staff, Subject, Session, CustomUser, Course, StudentResult
from .audit_logger import log_activity
from .forms import MarkEntryForm, MarkFilterForm


@login_required
def add_mark(request):
    """Staff can enter marks for students."""
    staff = get_object_or_404(Staff, admin=request.user)
    subjects = Subject.objects.filter(staff=staff)
    sessions = Session.objects.all()

    if request.method == 'POST':
        form = MarkEntryForm(request.POST)
        if form.is_valid():
            try:
                mark = form.save(commit=False)
                mark.entered_by = staff
                mark.clean()
                mark.save()
                log_activity(request, 'ADD_MARKS', 'Marks', f"Added {mark.exam_type} marks for {mark.student.admin.first_name} in {mark.subject.name}: {mark.marks_obtained}/{mark.max_marks}.")
                messages.success(request, f"Marks saved successfully for {mark.student.admin.first_name} {mark.student.admin.last_name}!")
                return redirect('view_marks')
            except Exception as e:
                messages.error(request, f"Error saving marks: {str(e)}")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = MarkEntryForm()
        form.fields['subject'].queryset = subjects

    context = {
        'form': form,
        'subjects': subjects,
        'sessions': sessions,
        'page_title': 'Add Marks'
    }
    return render(request, 'staff_template/mark_entry.html', context)


@login_required
def view_marks(request):
    """Staff/Admin view marks with filters."""
    marks = Mark.objects.select_related('student', 'subject', 'session').all()
    filter_form = MarkFilterForm(request.GET or None)

    # Apply course filter for course admins
    admin_course = None
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            admin_course = admin.course
            marks = marks.filter(student__course=admin_course)
            filter_form.fields['student'].queryset = Student.objects.filter(course=admin_course)
            filter_form.fields['subject'].queryset = Subject.objects.filter(course=admin_course)

    if filter_form.is_valid():
        student = filter_form.cleaned_data.get('student')
        subject = filter_form.cleaned_data.get('subject')
        semester = filter_form.cleaned_data.get('semester')
        exam_type = filter_form.cleaned_data.get('exam_type')

        if student:
            marks = marks.filter(student=student)
        if subject:
            marks = marks.filter(subject=subject)
        if semester:
            marks = marks.filter(semester=semester)
        if exam_type:
            marks = marks.filter(exam_type=exam_type)

    context = {
        'marks': marks,
        'filter_form': filter_form,
        'page_title': 'View Marks'
    }
    return render(request, 'staff_template/view_marks.html', context)


@login_required
def edit_mark(request, mark_id):
    """Staff/Admin can update entered marks."""
    mark = get_object_or_404(Mark, id=mark_id)
    staff = None
    if request.user.user_type == '2':
        staff = get_object_or_404(Staff, admin=request.user)

    # Course admin can only edit marks for their own course students
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            if mark.student.course != admin.course:
                messages.error(request, "You do not have permission to edit marks for students from another course.")
                return redirect('view_marks')

    if request.method == 'POST':
        form = MarkEntryForm(request.POST, instance=mark)
        if form.is_valid():
            try:
                updated_mark = form.save(commit=False)
                if staff:
                    updated_mark.entered_by = staff
                updated_mark.clean()
                updated_mark.save()
                messages.success(request, "Marks updated successfully!")
            except Exception as e:
                messages.error(request, f"Error updating marks: {str(e)}")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = MarkEntryForm(instance=mark)
        if staff:
            form.fields['subject'].queryset = Subject.objects.filter(staff=staff)

    context = {
        'form': form,
        'mark': mark,
        'page_title': 'Edit Marks'
    }
    return render(request, 'staff_template/edit_mark.html', context)


@login_required
def delete_mark(request, mark_id):
    """Admin can delete marks records with confirmation."""
    if request.user.user_type != '1':
        messages.error(request, "You do not have permission to delete marks.")
        return redirect('view_marks')

    mark = get_object_or_404(Mark, id=mark_id)
    
    # Course admin can only delete marks for their own course students
    admin = None
    if hasattr(request.user, 'admin'):
        admin = request.user.admin
    if admin and admin.course and not admin.is_super_admin:
        if mark.student.course != admin.course:
            messages.error(request, "You do not have permission to delete marks for students from another course.")
            return redirect('admin_marks')
    
    if request.method == 'POST':
        log_activity(request, 'DELETE_MARKS', 'Marks', f"Deleted marks ID {mark_id} for {mark.student.admin.first_name} ({mark.subject.name}).")
        student_name = f"{mark.student.admin.first_name} {mark.student.admin.last_name}"
        mark.delete()
        messages.success(request, f"Marks deleted for {student_name}.")
        return redirect('admin_marks')

    context = {
        'mark': mark,
        'page_title': 'Delete Marks'
    }
    return render(request, 'hod_template/admin_delete_mark.html', context)


@login_required
def admin_marks(request):
    """Admin oversight of all marks with delete option."""
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')

    # Get admin course for filtering
    admin_course = None
    if hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            admin_course = admin.course

    marks = Mark.objects.select_related('student', 'subject', 'entered_by').all()
    filter_form = MarkFilterForm(request.GET or None)

    # Apply course filter for course admins
    if admin_course:
        marks = marks.filter(student__course=admin_course)
        filter_form.fields['student'].queryset = Student.objects.filter(course=admin_course)
        filter_form.fields['subject'].queryset = Subject.objects.filter(course=admin_course)

    if filter_form.is_valid():
        student = filter_form.cleaned_data.get('student')
        subject = filter_form.cleaned_data.get('subject')
        semester = filter_form.cleaned_data.get('semester')
        exam_type = filter_form.cleaned_data.get('exam_type')

        if student:
            marks = marks.filter(student=student)
        if subject:
            marks = marks.filter(subject=subject)
        if semester:
            marks = marks.filter(semester=semester)
        if exam_type:
            marks = marks.filter(exam_type=exam_type)

    context = {
        'marks': marks,
        'filter_form': filter_form,
        'page_title': 'Admin - Manage Marks'
    }
    return render(request, 'hod_template/admin_marks.html', context)


@login_required
def admin_view_results(request):
    """Admin/Staff view of all student results with course and student ID filters."""
    if request.user.user_type not in ['1', '2']:
        messages.error(request, "Access denied.")
        return redirect('home_page')

    # Get admin course for filtering
    admin_course = None
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            admin_course = admin.course

    results = StudentResult.objects.select_related('student__admin', 'student__course', 'subject').all()
    students = Student.objects.select_related('admin', 'course').all()
    courses = Course.objects.all()

    # Apply course filter for course admins
    if admin_course:
        results = results.filter(student__course=admin_course)
        students = students.filter(course=admin_course)
        courses = Course.objects.filter(id=admin_course.id)

    # Filters
    course_id = request.GET.get('course', '')
    student_id = request.GET.get('student_id', '')

    if course_id:
        results = results.filter(student__course_id=course_id)
        students = students.filter(course_id=course_id)

    if student_id:
        results = results.filter(student_id=student_id)

    # Build result rows with computed totals
    result_rows = []
    for result in results:
        test = result.test or 0
        exam = result.exam or 0
        total = round(test + exam, 1)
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
        elif total >= 40:
            grade = 'E'
        else:
            grade = 'F'

        result_rows.append({
            'student': result.student,
            'subject': result.subject,
            'test': test,
            'exam': exam,
            'total': total,
            'grade': grade,
            'pass': total >= 40,
        })

    context = {
        'result_rows': result_rows,
        'courses': courses,
        'students': students,
        'selected_course': course_id,
        'selected_student': student_id,
        'page_title': 'View All Results'
    }
    return render(request, 'hod_template/admin_view_results.html', context)


@login_required
def student_marks_view(request):
    """Students can view their marks and results."""
    student = get_object_or_404(Student, admin=request.user)
    marks = Mark.objects.filter(student=student).select_related('subject')

    # Calculate results per subject
    subject_results = []
    subjects = student.subjects.all()
    for subject in subjects:
        subject_marks = marks.filter(subject=subject)
        internal = subject_marks.filter(exam_type='Internal').first()
        external = subject_marks.filter(exam_type='External').first()
        assignment = subject_marks.filter(exam_type='Assignment').first()

        total_obtained = Decimal('0')
        total_max = Decimal('0')
        if internal:
            total_obtained += internal.marks_obtained
            total_max += internal.max_marks
        if external:
            total_obtained += external.marks_obtained
            total_max += external.max_marks
        if assignment:
            total_obtained += assignment.marks_obtained
            total_max += assignment.max_marks

        percentage = 0
        grade = 'N/A'
        grade_point = 0
        if total_max > 0:
            percentage = round((float(total_obtained) / float(total_max)) * 100, 2)
            if percentage >= 90:
                grade = 'A+'
                grade_point = 10.0
            elif percentage >= 80:
                grade = 'A'
                grade_point = 9.0
            elif percentage >= 70:
                grade = 'B'
                grade_point = 8.0
            elif percentage >= 60:
                grade = 'C'
                grade_point = 7.0
            elif percentage >= 50:
                grade = 'D'
                grade_point = 6.0
            elif percentage >= 40:
                grade = 'E'
                grade_point = 5.0
            else:
                grade = 'F'
                grade_point = 0.0

        subject_results.append({
            'subject': subject,
            'internal': internal,
            'external': external,
            'assignment': assignment,
            'total_obtained': total_obtained,
            'total_max': total_max,
            'percentage': percentage,
            'grade': grade,
            'grade_point': grade_point,
            'pass': percentage >= 40
        })

    # Calculate CGPA
    total_grade_points = sum([r['grade_point'] for r in subject_results])
    cgpa = round(total_grade_points / len(subject_results), 2) if subject_results else 0

    context = {
        'student': student,
        'marks': marks,
        'subject_results': subject_results,
        'cgpa': cgpa,
        'page_title': 'My Marks & Results'
    }
    return render(request, 'student_template/student_marks.html', context)


@login_required
def student_performance_chart(request):
    """AJAX endpoint for Chart.js performance data."""
    student = get_object_or_404(Student, admin=request.user)
    marks = Mark.objects.filter(student=student).select_related('subject')

    labels = []
    data = []
    for mark in marks:
        labels.append(f"{mark.subject.name} ({mark.exam_type})")
        data.append(float(mark.percentage()))

    return JsonResponse({'labels': labels, 'data': data})


@login_required
def performance_analysis(request):
    """Student performance analysis with charts."""
    student = get_object_or_404(Student, admin=request.user)
    context = {
        'student': student,
        'page_title': 'Performance Analysis'
    }
    return render(request, 'student_template/performance_analysis.html', context)


@login_required
def export_marks_excel(request):
    """Export marks to Excel (.xlsx)."""
    if not OPENPYXL_AVAILABLE:
        messages.error(request, "Excel export is not available. Please install openpyxl.")
        return redirect('view_marks')

    marks = Mark.objects.select_related('student', 'subject', 'session').all()
    filter_form = MarkFilterForm(request.GET or None)

    # Apply course filter for course admins (same as view_marks)
    admin_course = None
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            admin_course = admin.course
            marks = marks.filter(student__course=admin_course)
            filter_form.fields['student'].queryset = Student.objects.filter(course=admin_course)
            filter_form.fields['subject'].queryset = Subject.objects.filter(course=admin_course)

    if filter_form.is_valid():
        student = filter_form.cleaned_data.get('student')
        subject = filter_form.cleaned_data.get('subject')
        semester = filter_form.cleaned_data.get('semester')
        exam_type = filter_form.cleaned_data.get('exam_type')

        if student:
            marks = marks.filter(student=student)
        if subject:
            marks = marks.filter(subject=subject)
        if semester:
            marks = marks.filter(semester=semester)
        if exam_type:
            marks = marks.filter(exam_type=exam_type)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Marks Report"

    # Header
    headers = ['Student Name', 'USN', 'Subject', 'Exam Type', 'Marks Obtained', 'Max Marks', 'Percentage', 'Grade', 'Semester', 'Session', 'Entered By', 'Date']
    ws.append(headers)

    # Style header
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        cell.alignment = Alignment(horizontal='center')

    # Data rows
    for mark in marks:
        ws.append([
            f"{mark.student.admin.first_name} {mark.student.admin.last_name}",
            mark.student.usn or 'N/A',
            mark.subject.name,
            mark.exam_type,
            float(mark.marks_obtained),
            float(mark.max_marks),
            mark.percentage(),
            mark.grade(),
            mark.semester or 'N/A',
            str(mark.session) if mark.session else 'N/A',
            f"{mark.entered_by.admin.first_name} {mark.entered_by.admin.last_name}" if mark.entered_by else 'N/A',
            mark.created_at.strftime('%Y-%m-%d')
        ])

    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="marks_report.xlsx"'
    wb.save(response)
    return response


@login_required
def generate_report_card_pdf(request):
    """Generate PDF report card for a student."""
    if request.user.user_type == '3':
        student = get_object_or_404(Student, admin=request.user)
    else:
        student_id = request.GET.get('student_id')
        student = get_object_or_404(Student, id=student_id)

    # Course admin can only generate report cards for their own course students
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            if student.course != admin.course:
                messages.error(request, "You do not have permission to generate report cards for students from another course.")
                return redirect('admin_view_results')

    marks = Mark.objects.filter(student=student).select_related('subject')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_card_{student.usn or student.id}.pdf"'

    doc = SimpleDocTemplate(response, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()

    # Title
    title = Paragraph("<b>COLLEGE ERP - REPORT CARD</b>", styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 0.2 * inch))

    # Student Info
    info_data = [
        ['Student Name:', f"{student.admin.first_name} {student.admin.last_name}"],
        ['USN:', student.usn or 'N/A'],
        ['Course:', student.course.name if student.course else 'N/A'],
        ['Session:', str(student.session) if student.session else 'N/A'],
    ]
    info_table = Table(info_data, colWidths=[2 * inch, 4 * inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.3 * inch))

    # Marks Table
    table_data = [['Subject', 'Exam Type', 'Marks', 'Max', '%', 'Grade']]
    total_obtained = Decimal('0')
    total_max = Decimal('0')

    for mark in marks:
        table_data.append([
            mark.subject.name,
            mark.exam_type,
            str(mark.marks_obtained),
            str(mark.max_marks),
            str(mark.percentage()),
            mark.grade()
        ])
        total_obtained += mark.marks_obtained
        total_max += mark.max_marks

    if total_max > 0:
        overall_pct = round((float(total_obtained) / float(total_max)) * 100, 2)
        if overall_pct >= 90:
            overall_grade = 'A+'
        elif overall_pct >= 80:
            overall_grade = 'A'
        elif overall_pct >= 70:
            overall_grade = 'B'
        elif overall_pct >= 60:
            overall_grade = 'C'
        elif overall_pct >= 50:
            overall_grade = 'D'
        elif overall_pct >= 40:
            overall_grade = 'E'
        else:
            overall_grade = 'F'
    else:
        overall_pct = 0
        overall_grade = 'N/A'

    marks_table = Table(table_data, colWidths=[2.5 * inch, 1.2 * inch, 0.8 * inch, 0.8 * inch, 0.8 * inch, 0.8 * inch])
    marks_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#366092')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(marks_table)
    elements.append(Spacer(1, 0.3 * inch))

    # Summary
    summary_data = [
        ['Total Marks Obtained:', str(total_obtained)],
        ['Total Max Marks:', str(total_max)],
        ['Overall Percentage:', f"{overall_pct}%"],
        ['Overall Grade:', overall_grade],
    ]
    summary_table = Table(summary_data, colWidths=[2.5 * inch, 2 * inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(summary_table)

    doc.build(elements)
    return response


@csrf_exempt
def get_student_by_usn(request):
    """AJAX endpoint to auto-fetch student by USN or ID."""
    query = request.POST.get('query', '')
    if not query:
        return JsonResponse({'found': False})

    try:
        student = Student.objects.get(usn=query)
        return JsonResponse({
            'found': True,
            'id': student.id,
            'name': f"{student.admin.first_name} {student.admin.last_name}",
            'usn': student.usn,
            'course': student.course.name if student.course else 'N/A',
        })
    except Student.DoesNotExist:
        pass

    try:
        student = Student.objects.get(id=int(query))
        return JsonResponse({
            'found': True,
            'id': student.id,
            'name': f"{student.admin.first_name} {student.admin.last_name}",
            'usn': student.usn,
            'course': student.course.name if student.course else 'N/A',
        })
    except (Student.DoesNotExist, ValueError):
        return JsonResponse({'found': False})


@csrf_exempt
def get_students_by_subject_session(request):
    """AJAX endpoint to fetch students by subject and session for marks entry."""
    subject_id = request.POST.get('subject')
    session_id = request.POST.get('session')

    if not subject_id or not session_id:
        return JsonResponse({'students': []})

    try:
        subject = get_object_or_404(Subject, id=subject_id)
        session = get_object_or_404(Session, id=session_id)
        students = Student.objects.filter(course=subject.course, session=session)
        student_data = []
        for student in students:
            student_data.append({
                'id': student.id,
                'name': f"{student.admin.last_name} {student.admin.first_name}",
                'usn': student.usn or 'N/A'
            })
        return JsonResponse({'students': student_data})
    except Exception as e:
        return JsonResponse({'students': [], 'error': str(e)})

