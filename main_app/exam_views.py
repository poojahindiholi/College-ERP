from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from django.urls import reverse_lazy
from .audit_logger import log_activity
from .forms import ExamForm
from .models import Exam, HallTicket, StudentResult, Student, Subject, Staff, Session, Course, Mark
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from django.db.models import Sum
from reportlab.lib.pagesizes import letter
# from reportlab.lib.utils import simpleProducer
import uuid
from django.utils import timezone
from decimal import Decimal

@login_required
def exam_list(request):
    exams = Exam.objects.filter(session__start_year__year=timezone.now().year).order_by('-date')
    
    # Filter by admin course if applicable
    admin_course = None
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            admin_course = admin.course
            exams = exams.filter(subject__course=admin_course)
    
    context = {
        'exams': exams,
        'page_title': 'Exam Schedule'
    }
    return render(request, 'hod_template/exam_list.html', context)

@login_required
def create_exam(request):
    admin_course = None
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            admin_course = admin.course

    if request.method == 'POST':
        form = ExamForm(request.POST)
        if admin_course:
            # Validate that the selected subject belongs to admin's course
            subject = form.data.get('subject')
            if subject:
                try:
                    subj = Subject.objects.get(id=subject)
                    if subj.course != admin_course:
                        messages.error(request, 'You can only schedule exams for subjects in your course.')
                        return redirect('exam_list')
                except Subject.DoesNotExist:
                    pass
        if form.is_valid():
            form.save()
            messages.success(request, 'Exam scheduled successfully.')
    else:
        form = ExamForm()
        if admin_course:
            form.fields['subject'].queryset = Subject.objects.filter(course=admin_course)
    return render(request, 'hod_template/exam_form.html', {'form': form, 'page_title': 'Schedule Exam'})

@login_required
def generate_hall_ticket(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    
    # Course admin can only generate hall tickets for their own course exams
    admin_course = None
    if request.user.user_type == '1' and hasattr(request.user, 'admin'):
        admin = request.user.admin
        if admin.course and not admin.is_super_admin:
            admin_course = admin.course
            if exam.subject.course != admin_course:
                messages.error(request, 'You do not have permission to generate hall tickets for exams in other courses.')
                return redirect('exam_list')
    
    students = Student.objects.filter(session=exam.session, subjects=exam.subject)
    for student in students:
        ticket_no, created = HallTicket.objects.get_or_create(
            student=student,
            exam=exam,
            defaults={'ticket_no': str(uuid.uuid4())[:8].upper()}
        )
        if created:
            # Generate PDF
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="hallticket_{ticket_no.ticket_no}.pdf"'
            p = canvas.Canvas(response, pagesize=letter)
            p.drawString(100, 750, "College ERP")
            p.drawString(100, 730, f"Hall Ticket: {ticket_no.ticket_no}")
            p.drawString(100, 710, f"Student: {student.admin.first_name} {student.admin.last_name}")
            p.drawString(100, 690, f"USN: {student.usn}")
            p.drawString(100, 670, f"Exam: {exam.name}")
            p.drawString(100, 650, f"Date: {exam.date}, Time: {exam.time}")
            p.drawString(100, 630, f"Room: {exam.room}")
            p.save()
            return response
    messages.success(request, 'Hall tickets generated.')
    return redirect('exam_list')

@login_required
def student_timetable(request):
    student = Student.objects.get(admin=request.user)
    exams = Exam.objects.filter(subject__in=student.subjects.all(), session=student.session)
    context = {'exams': exams, 'page_title': 'Exam Timetable'}
    return render(request, 'student_template/exam_timetable.html', context)

@login_required
def student_grade_card(request):
    student = Student.objects.get(admin=request.user)
    # Use same Mark aggregation as student_view_result for consistency
    course_subjects = Subject.objects.filter(course=student.course).order_by('id')[:6]
    results = []
    total_sgpa = 0
    
    for subject in course_subjects:
        internal_marks = Mark.objects.filter(student=student, subject=subject, exam_type='Internal').aggregate(s=Sum('marks_obtained'))['s'] or 0
        external_marks = Mark.objects.filter(student=student, subject=subject, exam_type='External').aggregate(s=Sum('marks_obtained'))['s'] or 0
        total = float(internal_marks + external_marks)
        
        # Grade/SGPA logic matching requirements
        if total >= 90:
            grade = 'A+'
            sgpa = 10.0
        elif total >= 80:
            grade = 'A'
            sgpa = 9.0
        elif total >= 70:
            grade = 'B'
            sgpa = 8.0
        elif total >= 60:
            grade = 'C'
            sgpa = 7.0
        elif total >= 50:
            grade = 'D'
            sgpa = 6.0
        else:
            grade = 'F'
            sgpa = 0.0
        
        results.append({
            'subject': subject,
            'test': round(float(internal_marks), 1),  # Map internal to test
            'exam': round(float(external_marks), 1),  # Map external to exam
            'grade': grade,
            'sgpa': sgpa
        })
        total_sgpa += sgpa
    
    cgpa = round(total_sgpa / len(course_subjects), 2) if course_subjects else 0
    
    context = {
        'results': results,
        'cgpa': cgpa,
        'page_title': 'Grade Card'
    }
    return render(request, 'student_template/grade_card.html', context)

@login_required
def staff_marks_entry(request):
    staff = Staff.objects.get(admin=request.user)
    subjects = Subject.objects.filter(staff=staff)
    if request.method == 'POST':
        student_id = request.POST['student_id']
        subject_id = request.POST['subject_id']
        test = float(request.POST['test'])
        exam = float(request.POST['exam'])
        result, created = StudentResult.objects.get_or_create(
            student_id=student_id,
            subject_id=subject_id,
            defaults={'test': test, 'exam': exam}
        )
        if not created:
            result.test = test
            result.exam = exam
        result.save()
        # Full grade calculation
        total = test + exam
        if total >= 90:
            result.grade = 'A+'
            result.sgpa = Decimal('10.0')
        elif total >= 80:
            result.grade = 'A'
            result.sgpa = Decimal('9.0')
        elif total >= 70:
            result.grade = 'B'
            result.sgpa = Decimal('8.0')
        elif total >= 60:
            result.grade = 'C'
            result.sgpa = Decimal('7.0')
        elif total >= 50:
            result.grade = 'D'
            result.sgpa = Decimal('6.0')
        elif total >= 40:
            result.grade = 'E'
            result.sgpa = Decimal('5.0')
        else:
            result.grade = 'F'
            result.sgpa = Decimal('0.0')
        result.save()
        messages.success(request, f'Marks saved for {result.student.admin.first_name}. Grade: {result.grade}, SGPA: {result.sgpa}')
        return redirect('staff_marks_entry')
    context = {'subjects': subjects}
    return render(request, 'staff_template/marks_entry.html', context)

