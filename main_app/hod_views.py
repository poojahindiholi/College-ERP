import json
import requests
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse, JsonResponse
from django.shortcuts import (HttpResponse, HttpResponseRedirect,
                              get_object_or_404, redirect, render)
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import UpdateView

from .audit_logger import log_activity
from .forms import *
from .models import *


def get_admin_course(request):
    """Helper to get the course assigned to the current admin.
    Returns None if super admin or no course assigned."""
    try:
        admin = Admin.objects.get(admin=request.user)
        if admin.is_super_admin:
            return None  # Super admin sees all
        return admin.course
    except Admin.DoesNotExist:
        return None


def course_filter_queryset(queryset, course_field, course):
    """Helper to filter a queryset by course if course is not None."""
    if course:
        return queryset.filter(**{course_field: course})
    return queryset


def admin_home(request):
    admin_course = get_admin_course(request)
    
    # Filter by course if admin is course-specific
    staff_qs = course_filter_queryset(Staff.objects.all(), 'course', admin_course)
    student_qs = course_filter_queryset(Student.objects.all(), 'course', admin_course)
    subject_qs = course_filter_queryset(Subject.objects.all(), 'course', admin_course)
    course_qs = Course.objects.all() if admin_course is None else Course.objects.filter(id=admin_course.id)
    
    total_staff = staff_qs.count()
    total_students = student_qs.count()
    total_subject = subject_qs.count()
    total_course = course_qs.count()
    
    attendance_list = []
    subject_list = []
    for subject in subject_qs:
        attendance_count = Attendance.objects.filter(subject=subject).count()
        subject_list.append(subject.name[:7])
        attendance_list.append(attendance_count)

    # Total Subjects and students in Each Course
    course_name_list = []
    subject_count_list = []
    student_count_list_in_course = []

    for course in course_qs:
        subjects = Subject.objects.filter(course_id=course.id).count()
        students = Student.objects.filter(course_id=course.id).count()
        course_name_list.append(course.name)
        subject_count_list.append(subjects)
        student_count_list_in_course.append(students)
    
    subject_all = subject_qs
    subject_list = []
    student_count_list_in_subject = []
    for subject in subject_all:
        course = Course.objects.get(id=subject.course.id)
        student_count = Student.objects.filter(course_id=course.id).count()
        subject_list.append(subject.name)
        student_count_list_in_subject.append(student_count)

    # For Students
    student_attendance_present_list=[]
    student_attendance_leave_list=[]
    student_name_list=[]

    students = student_qs
    for student in students:
        attendance = AttendanceReport.objects.filter(student_id=student.id, status=True).count()
        absent = AttendanceReport.objects.filter(student_id=student.id, status=False).count()
        leave = LeaveReportStudent.objects.filter(student_id=student.id, status=1).count()
        student_attendance_present_list.append(attendance)
        student_attendance_leave_list.append(leave+absent)
        student_name_list.append(student.admin.first_name)

    context = {
        'page_title': "Administrative Dashboard",
        'total_students': total_students,
        'total_staff': total_staff,
        'total_course': total_course,
        'total_subject': total_subject,
        'subject_list': subject_list,
        'attendance_list': attendance_list,
        'student_attendance_present_list': student_attendance_present_list,
        'student_attendance_leave_list': student_attendance_leave_list,
        "student_name_list": student_name_list,
        "student_count_list_in_subject": student_count_list_in_subject,
        "student_count_list_in_course": student_count_list_in_course,
        "course_name_list": course_name_list,
        'admin_course': admin_course,
        'is_super_admin': admin_course is None and request.user.user_type == '1',
    }
    return render(request, 'hod_template/home_content.html', context)


def add_staff(request):
    admin_course = get_admin_course(request)
    form = StaffForm(request.POST or None, request.FILES or None)
    context = {'form': form, 'page_title': 'Add Staff'}
    if admin_course:
        form.fields['course'].queryset = Course.objects.filter(id=admin_course.id)
        form.fields['course'].initial = admin_course
    if request.method == 'POST':
        if form.is_valid():
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            address = form.cleaned_data.get('address')
            email = form.cleaned_data.get('email')
            gender = form.cleaned_data.get('gender')
            password = form.cleaned_data.get('password')
            course = admin_course or form.cleaned_data.get('course')
            passport = request.FILES.get('profile_pic')
            fs = FileSystemStorage()
            filename = fs.save(passport.name, passport)
            passport_url = fs.url(filename)
            try:
                user = CustomUser.objects.create_user(
                    email=email, password=password, user_type=2, first_name=first_name, last_name=last_name, profile_pic=passport_url)
                user.gender = gender
                user.address = address
                user.staff.course = course
                user.staff.save()
                user.save()
                messages.success(request, "Successfully Added")

            except Exception as e:
                messages.error(request, "Could Not Add " + str(e))
        else:
            messages.error(request, "Please fulfil all requirements")

    return render(request, 'hod_template/add_staff_template.html', context)


def add_student(request):
    admin_course = get_admin_course(request)
    student_form = StudentForm(request.POST or None, request.FILES or None)
    context = {'form': student_form, 'page_title': 'Add Student'}
    if admin_course:
        student_form.fields['course'].queryset = Course.objects.filter(id=admin_course.id)
        student_form.fields['course'].initial = admin_course
        student_form.fields['subjects'].queryset = Subject.objects.filter(course=admin_course)
    if request.method == 'POST':
        if student_form.is_valid():
            first_name = student_form.cleaned_data.get('first_name')
            last_name = student_form.cleaned_data.get('last_name')
            address = student_form.cleaned_data.get('address')
            email = student_form.cleaned_data.get('email')
            gender = student_form.cleaned_data.get('gender')
            password = student_form.cleaned_data.get('password')
            course = admin_course or student_form.cleaned_data.get('course')
            session = student_form.cleaned_data.get('session')
            subjects = student_form.cleaned_data.get('subjects')
            passport = request.FILES['profile_pic']
            fs = FileSystemStorage()
            filename = fs.save(passport.name, passport)
            passport_url = fs.url(filename)
            try:
                user = CustomUser.objects.create_user(
                    email=email, password=password, user_type=3, first_name=first_name, last_name=last_name, profile_pic=passport_url)
                user.gender = gender
                user.address = address
                user.student.session = session
                user.student.course = course
                user.student.save()
                user.student.subjects.set(subjects if subjects else [])
                user.save()
                messages.success(request, "Successfully Added")
            except Exception as e:
                messages.error(request, "Could Not Add: " + str(e))
        else:
            messages.error(request, "Could Not Add: ")
    return render(request, 'hod_template/add_student_template.html', context)


def add_course(request):
    form = CourseForm(request.POST or None)
    context = {
        'form': form,
        'page_title': 'Add Course'
    }
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            try:
                course = Course()
                course.name = name
                course.save()
                messages.success(request, "Successfully Added")
            except:
                messages.error(request, "Could Not Add")
        else:
            messages.error(request, "Could Not Add")
    return render(request, 'hod_template/add_course_template.html', context)


def add_subject(request):
    admin_course = get_admin_course(request)
    form = SubjectForm(request.POST or None)
    context = {
        'form': form,
        'page_title': 'Add Subject'
    }
    if admin_course:
        form.fields['course'].queryset = Course.objects.filter(id=admin_course.id)
        form.fields['course'].initial = admin_course
        form.fields['staff'].queryset = Staff.objects.filter(course=admin_course)
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            course = admin_course or form.cleaned_data.get('course')
            staff = form.cleaned_data.get('staff')
            try:
                subject = Subject()
                subject.name = name
                subject.staff = staff
                subject.course = course
                subject.save()
                messages.success(request, "Successfully Added")

            except Exception as e:
                messages.error(request, "Could Not Add " + str(e))
        else:
            messages.error(request, "Fill Form Properly")

    return render(request, 'hod_template/add_subject_template.html', context)


def manage_staff(request):
    admin_course = get_admin_course(request)
    allStaff = CustomUser.objects.filter(user_type=2)
    if admin_course:
        allStaff = allStaff.filter(staff__course=admin_course)
    context = {
        'allStaff': allStaff,
        'page_title': 'Manage Staff'
    }
    return render(request, "hod_template/manage_staff.html", context)


def manage_student(request):
    admin_course = get_admin_course(request)
    students = CustomUser.objects.filter(user_type=3)
    if admin_course:
        students = students.filter(student__course=admin_course)
    student_data = []
    for user in students:
        student = user.student
        total_attendance = AttendanceReport.objects.filter(student=student).count()
        total_present = AttendanceReport.objects.filter(student=student, status=True).count()
        total_absent = total_attendance - total_present
        if total_attendance == 0:
            percent_present = percent_absent = 0
        else:
            percent_present = round((total_present / total_attendance) * 100, 1)
            percent_absent = round(100 - percent_present, 1)
        student_data.append({
            'user': user,
            'student': student,
            'total_attendance': total_attendance,
            'total_present': total_present,
            'total_absent': total_absent,
            'percent_present': percent_present,
            'percent_absent': percent_absent,
        })
    context = {
        'students': student_data,
        'page_title': 'Manage Students'
    }
    return render(request, "hod_template/manage_student.html", context)


def view_student_attendance(request, student_id):
    admin_course = get_admin_course(request)
    student = get_object_or_404(Student, id=student_id)
    
    # Course admin can only view attendance for their own course students
    if admin_course and student.course != admin_course:
        messages.error(request, "You do not have permission to view attendance for students from another course.")
        return redirect(reverse('manage_student'))
    
    subjects = student.subjects.all()
    total_attendance = AttendanceReport.objects.filter(student=student).count()
    total_present = AttendanceReport.objects.filter(student=student, status=True).count()
    total_absent = total_attendance - total_present
    if total_attendance == 0:
        percent_present = percent_absent = 0
    else:
        percent_present = round((total_present / total_attendance) * 100, 1)
        percent_absent = round(100 - percent_present, 1)

    subject_attendance = []
    subject_names = []
    data_present = []
    data_absent = []
    for subject in subjects:
        attendance = Attendance.objects.filter(subject=subject)
        present_count = AttendanceReport.objects.filter(
            attendance__in=attendance, status=True, student=student).count()
        absent_count = AttendanceReport.objects.filter(
            attendance__in=attendance, status=False, student=student).count()
        total = present_count + absent_count
        if total == 0:
            sub_present_pct = sub_absent_pct = 0
        else:
            sub_present_pct = round((present_count / total) * 100, 1)
            sub_absent_pct = round(100 - sub_present_pct, 1)
        subject_attendance.append({
            'subject': subject,
            'present_count': present_count,
            'absent_count': absent_count,
            'total': total,
            'percent_present': sub_present_pct,
            'percent_absent': sub_absent_pct,
        })
        subject_names.append(subject.name)
        data_present.append(present_count)
        data_absent.append(absent_count)

    context = {
        'student': student,
        'page_title': f'Attendance Report - {student.admin.first_name} {student.admin.last_name}',
        'total_attendance': total_attendance,
        'total_present': total_present,
        'total_absent': total_absent,
        'percent_present': percent_present,
        'percent_absent': percent_absent,
        'subject_attendance': subject_attendance,
        'subject_names': subject_names,
        'data_present': data_present,
        'data_absent': data_absent,
    }
    return render(request, "hod_template/student_attendance_detail.html", context)


def manage_course(request):
    admin_course = get_admin_course(request)
    if admin_course:
        courses = Course.objects.filter(id=admin_course.id)
    else:
        courses = Course.objects.all()
    context = {
        'courses': courses,
        'page_title': 'Manage Courses'
    }
    return render(request, "hod_template/manage_course.html", context)


def manage_subject(request):
    admin_course = get_admin_course(request)
    subjects = Subject.objects.all()
    if admin_course:
        subjects = subjects.filter(course=admin_course)
    context = {
        'subjects': subjects,
        'page_title': 'Manage Subjects'
    }
    return render(request, "hod_template/manage_subject.html", context)


def edit_staff(request, staff_id):
    admin_course = get_admin_course(request)
    staff = get_object_or_404(Staff, id=staff_id)
    
    # Course admin can only edit staff from their own course
    if admin_course and staff.course != admin_course:
        messages.error(request, "You do not have permission to edit staff from another course.")
        return redirect(reverse('manage_staff'))
    
    form = StaffForm(request.POST or None, request.FILES or None, instance=staff)
    if admin_course:
        form.fields['course'].queryset = Course.objects.filter(id=admin_course.id)
    context = {
        'form': form,
        'staff_id': staff_id,
        'page_title': 'Edit Staff'
    }
    if request.method == 'POST':
        if form.is_valid():
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            address = form.cleaned_data.get('address')
            email = form.cleaned_data.get('email')
            gender = form.cleaned_data.get('gender')
            password = form.cleaned_data.get('password') or None
            course = admin_course or form.cleaned_data.get('course')
            passport = request.FILES.get('profile_pic') or None
            try:
                user = CustomUser.objects.get(id=staff.admin.id)
                user.email = email
                if password != None:
                    user.set_password(password)
                if passport != None:
                    fs = FileSystemStorage()
                    filename = fs.save(passport.name, passport)
                    passport_url = fs.url(filename)
                    user.profile_pic = passport_url
                user.first_name = first_name
                user.last_name = last_name
                user.gender = gender
                user.address = address
                staff.course = course
                user.save()
                staff.save()
                messages.success(request, "Successfully Updated")
            except Exception as e:
                messages.error(request, "Could Not Update " + str(e))
        else:
            messages.error(request, "Please fill form properly")
    return render(request, "hod_template/edit_staff_template.html", context)


def edit_student(request, student_id):
    admin_course = get_admin_course(request)
    student = get_object_or_404(Student, id=student_id)
    
    # Course admin can only edit students from their own course
    if admin_course and student.course != admin_course:
        messages.error(request, "You do not have permission to edit students from another course.")
        return redirect(reverse('manage_student'))
    
    form = StudentForm(request.POST or None, request.FILES or None, instance=student)
    if admin_course:
        form.fields['course'].queryset = Course.objects.filter(id=admin_course.id)
        form.fields['subjects'].queryset = Subject.objects.filter(course=admin_course)
    context = {
        'form': form,
        'student_id': student_id,
        'page_title': 'Edit Student'
    }
    if request.method == 'POST':
        if form.is_valid():
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            address = form.cleaned_data.get('address')
            email = form.cleaned_data.get('email')
            gender = form.cleaned_data.get('gender')
            password = form.cleaned_data.get('password') or None
            course = admin_course or form.cleaned_data.get('course')
            session = form.cleaned_data.get('session')
            subjects = form.cleaned_data.get('subjects')
            passport = request.FILES.get('profile_pic') or None
            try:
                user = CustomUser.objects.get(id=student.admin.id)
                if passport != None:
                    fs = FileSystemStorage()
                    filename = fs.save(passport.name, passport)
                    passport_url = fs.url(filename)
                    user.profile_pic = passport_url
                user.email = email
                if password != None:
                    user.set_password(password)
                user.first_name = first_name
                user.last_name = last_name
                student.session = session
                user.gender = gender
                user.address = address
                student.course = course
                user.save()
                student.save()
                student.subjects.set(subjects if subjects else [])
                messages.success(request, "Successfully Updated")
            except Exception as e:
                messages.error(request, "Could Not Update " + str(e))
        else:
            messages.error(request, "Please Fill Form Properly!")
    return render(request, "hod_template/edit_student_template.html", context)


def edit_course(request, course_id):
    admin_course = get_admin_course(request)
    instance = get_object_or_404(Course, id=course_id)
    
    # Course admin can only edit their own course
    if admin_course and instance.id != admin_course.id:
        messages.error(request, "You do not have permission to edit other courses.")
        return redirect(reverse('manage_course'))
    
    form = CourseForm(request.POST or None, instance=instance)
    context = {
        'form': form,
        'course_id': course_id,
        'page_title': 'Edit Course'
    }
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            try:
                course = Course.objects.get(id=course_id)
                course.name = name
                course.save()
                log_activity(request, 'UPDATE_COURSE', 'Courses', f"Updated course ID {course_id} to {name}.")
                messages.success(request, "Successfully Updated")
            except:
                messages.error(request, "Could Not Update")
        else:
            messages.error(request, "Could Not Update")

    return render(request, 'hod_template/edit_course_template.html', context)


def edit_subject(request, subject_id):
    admin_course = get_admin_course(request)
    instance = get_object_or_404(Subject, id=subject_id)
    
    # Course admin can only edit subjects from their own course
    if admin_course and instance.course != admin_course:
        messages.error(request, "You do not have permission to edit subjects from another course.")
        return redirect(reverse('manage_subject'))
    
    form = SubjectForm(request.POST or None, instance=instance)
    if admin_course:
        form.fields['course'].queryset = Course.objects.filter(id=admin_course.id)
        form.fields['staff'].queryset = Staff.objects.filter(course=admin_course)
    context = {
        'form': form,
        'subject_id': subject_id,
        'page_title': 'Edit Subject'
    }
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            course = admin_course or form.cleaned_data.get('course')
            staff = form.cleaned_data.get('staff')
            try:
                subject = Subject.objects.get(id=subject_id)
                subject.name = name
                subject.staff = staff
                subject.course = course
                subject.save()
                messages.success(request, "Successfully Updated")
            except Exception as e:
                messages.error(request, "Could Not Add " + str(e))
        else:
            messages.error(request, "Fill Form Properly")
    return render(request, 'hod_template/edit_subject_template.html', context)


def add_session(request):
    form = SessionForm(request.POST or None)
    context = {'form': form, 'page_title': 'Add Session'}
    if request.method == 'POST':
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Session Created")
            except Exception as e:
                messages.error(request, 'Could Not Add ' + str(e))
        else:
            messages.error(request, 'Fill Form Properly ')
    return render(request, "hod_template/add_session_template.html", context)


def manage_session(request):
    sessions = Session.objects.all()
    context = {'sessions': sessions, 'page_title': 'Manage Sessions'}
    return render(request, "hod_template/manage_session.html", context)


def edit_session(request, session_id):
    instance = get_object_or_404(Session, id=session_id)
    form = SessionForm(request.POST or None, instance=instance)
    context = {'form': form, 'session_id': session_id,
               'page_title': 'Edit Session'}
    if request.method == 'POST':
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Session Updated")
            except Exception as e:
                messages.error(
                    request, "Session Could Not Be Updated " + str(e))
                return render(request, "hod_template/edit_session_template.html", context)
        else:
            messages.error(request, "Invalid Form Submitted ")
            return render(request, "hod_template/edit_session_template.html", context)

    else:
        return render(request, "hod_template/edit_session_template.html", context)


@csrf_exempt
def check_email_availability(request):
    email = request.POST.get("email")
    try:
        user = CustomUser.objects.filter(email=email).exists()
        if user:
            return HttpResponse(True)
        return HttpResponse(False)
    except Exception as e:
        return HttpResponse(False)


@csrf_exempt
def get_subjects_by_course(request):
    course_id = request.POST.get("course_id")
    try:
        course = get_object_or_404(Course, id=course_id)
        subjects = Subject.objects.filter(course=course)
        data = []
        for subject in subjects:
            data.append({
                "id": subject.id,
                "name": subject.name
            })
        return JsonResponse(data, safe=False)
    except Exception as e:
        return JsonResponse([], safe=False)


@csrf_exempt
def student_feedback_message(request):
    admin_course = get_admin_course(request)
    if request.method != 'POST':
        feedbacks = FeedbackStudent.objects.all()
        if admin_course:
            feedbacks = feedbacks.filter(student__course=admin_course)
        context = {
            'feedbacks': feedbacks,
            'page_title': 'Student Feedback Messages'
        }
        return render(request, 'hod_template/student_feedback_template.html', context)
    else:
        feedback_id = request.POST.get('id')
        try:
            feedback = get_object_or_404(FeedbackStudent, id=feedback_id)
            # Course admin can only reply to feedback from their own course students
            if admin_course and feedback.student.course != admin_course:
                return HttpResponse(False)
            reply = request.POST.get('reply')
            feedback.reply = reply
            feedback.save()
            return HttpResponse(True)
        except Exception as e:
            return HttpResponse(False)


@csrf_exempt
def staff_feedback_message(request):
    admin_course = get_admin_course(request)
    if request.method != 'POST':
        feedbacks = FeedbackStaff.objects.all()
        if admin_course:
            feedbacks = feedbacks.filter(staff__course=admin_course)
        context = {
            'feedbacks': feedbacks,
            'page_title': 'Staff Feedback Messages'
        }
        return render(request, 'hod_template/staff_feedback_template.html', context)
    else:
        feedback_id = request.POST.get('id')
        try:
            feedback = get_object_or_404(FeedbackStaff, id=feedback_id)
            # Course admin can only reply to feedback from their own course staff
            if admin_course and feedback.staff.course != admin_course:
                return HttpResponse(False)
            reply = request.POST.get('reply')
            feedback.reply = reply
            feedback.save()
            return HttpResponse(True)
        except Exception as e:
            return HttpResponse(False)


@csrf_exempt
def view_staff_leave(request):
    admin_course = get_admin_course(request)
    if request.method != 'POST':
        allLeave = LeaveReportStaff.objects.all()
        if admin_course:
            allLeave = allLeave.filter(staff__course=admin_course)
        context = {
            'allLeave': allLeave,
            'page_title': 'Leave Applications From Staff'
        }
        return render(request, "hod_template/staff_leave_view.html", context)
    else:
        id = request.POST.get('id')
        status = request.POST.get('status')
        if (status == '1'):
            status = 1
        else:
            status = -1
        try:
            leave = get_object_or_404(LeaveReportStaff, id=id)
            # Course admin can only update leave for their own course staff
            if admin_course and leave.staff.course != admin_course:
                return HttpResponse(False)
            leave.status = status
            leave.save()
            return HttpResponse(True)
        except Exception as e:
            return False


@csrf_exempt
def view_student_leave(request):
    admin_course = get_admin_course(request)
    if request.method != 'POST':
        allLeave = LeaveReportStudent.objects.all()
        if admin_course:
            allLeave = allLeave.filter(student__course=admin_course)
        context = {
            'allLeave': allLeave,
            'page_title': 'Leave Applications From Students'
        }
        return render(request, "hod_template/student_leave_view.html", context)
    else:
        id = request.POST.get('id')
        status = request.POST.get('status')
        if (status == '1'):
            status = 1
        else:
            status = -1
        try:
            leave = get_object_or_404(LeaveReportStudent, id=id)
            # Course admin can only update leave for their own course students
            if admin_course and leave.student.course != admin_course:
                return HttpResponse(False)
            leave.status = status
            leave.save()
            return HttpResponse(True)
        except Exception as e:
            return False


def admin_view_attendance(request):
    admin_course = get_admin_course(request)
    subjects = Subject.objects.all()
    if admin_course:
        subjects = subjects.filter(course=admin_course)
    sessions = Session.objects.all()
    context = {
        'subjects': subjects,
        'sessions': sessions,
        'page_title': 'View Attendance'
    }

    return render(request, "hod_template/admin_view_attendance.html", context)


@csrf_exempt
def get_admin_attendance(request):
    subject_id = request.POST.get('subject')
    session_id = request.POST.get('session')
    attendance_date_id = request.POST.get('attendance_date_id')
    try:
        subject = get_object_or_404(Subject, id=subject_id)

        # Course admin can only view attendance for their own course subjects
        admin_course = get_admin_course(request)
        if admin_course and subject.course != admin_course:
            return JsonResponse({'error': 'You do not have permission to view attendance for this subject.'}, status=403)

        session = get_object_or_404(Session, id=session_id)
        attendance = get_object_or_404(
            Attendance, id=attendance_date_id, session=session)
        attendance_reports = AttendanceReport.objects.filter(
            attendance=attendance)
        json_data = []
        for report in attendance_reports:
            data = {
                "status":  str(report.status),
                "name": str(report.student)
            }
            json_data.append(data)
        return JsonResponse(json.dumps(json_data), safe=False)
    except Exception as e:
        return None


def admin_view_profile(request):
    admin = get_object_or_404(Admin, admin=request.user)
    form = AdminForm(request.POST or None, request.FILES or None,
                     instance=admin)
    context = {'form': form,
               'page_title': 'View/Edit Profile'
               }
    if request.method == 'POST':
        try:
            if form.is_valid():
                first_name = form.cleaned_data.get('first_name')
                last_name = form.cleaned_data.get('last_name')
                password = form.cleaned_data.get('password') or None
                passport = request.FILES.get('profile_pic') or None
                custom_user = admin.admin
                if password != None:
                    custom_user.set_password(password)
                if passport != None:
                    fs = FileSystemStorage()
                    filename = fs.save(passport.name, passport)
                    passport_url = fs.url(filename)
                    custom_user.profile_pic = passport_url
                custom_user.first_name = first_name
                custom_user.last_name = last_name
                custom_user.save()
                messages.success(request, "Profile Updated!")
                return redirect(reverse('admin_view_profile'))
            else:
                messages.error(request, "Invalid Data Provided")
        except Exception as e:
            messages.error(
                request, "Error Occured While Updating Profile " + str(e))
    return render(request, "hod_template/admin_view_profile.html", context)


def admin_notify_staff(request):
    admin_course = get_admin_course(request)
    staff = CustomUser.objects.filter(user_type=2)
    if admin_course:
        staff = staff.filter(staff__course=admin_course)
    context = {
        'page_title': "Send Notifications To Staff",
        'allStaff': staff
    }
    return render(request, "hod_template/staff_notification.html", context)


def admin_notify_student(request):
    admin_course = get_admin_course(request)
    student = CustomUser.objects.filter(user_type=3)
    if admin_course:
        student = student.filter(student__course=admin_course)
    context = {
        'page_title': "Send Notifications To Students",
        'students': student
    }
    return render(request, "hod_template/student_notification.html", context)


@csrf_exempt
def send_student_notification(request):
    id = request.POST.get('id')
    message = request.POST.get('message')
    student = get_object_or_404(Student, admin_id=id)
    try:
        url = "https://fcm.googleapis.com/fcm/send"
        body = {
            'notification': {
                'title': "Student Management System",
                'body': message,
                'click_action': reverse('student_view_notification'),
                'icon': static('dist/img/AdminLTELogo.png')
            },
            'to': student.admin.fcm_token
        }
        
        notification = NotificationStudent(student=student, message=message)
        notification.save()
    except Exception as e:
        return HttpResponse("False")


@csrf_exempt
def send_staff_notification(request):
    id = request.POST.get('id')
    message = request.POST.get('message')
    staff = get_object_or_404(Staff, admin_id=id)
    try:
        url = "https://fcm.googleapis.com/fcm/send"
        body = {
            'notification': {
                'title': "Student Management System",
                'body': message,
                'click_action': reverse('staff_view_notification'),
                'icon': static('dist/img/AdminLTELogo.png')
            },
            'to': staff.admin.fcm_token
        }
    
        notification = NotificationStaff(staff=staff, message=message)
        notification.save()
    except Exception as e:
        return HttpResponse("False")


def delete_staff(request, staff_id):
    admin_course = get_admin_course(request)
    staff_user = get_object_or_404(CustomUser, staff__id=staff_id)
    staff = staff_user.staff
    
    # Course admin can only delete staff from their own course
    if admin_course and staff.course != admin_course:
        messages.error(request, "You do not have permission to delete staff from another course.")
        return redirect(reverse('manage_staff'))
    
    log_activity(request, 'DELETE_STAFF', 'Staff', f"Deleted staff ID {staff_id}.")
    staff_user.delete()
    messages.success(request, "Staff deleted successfully!")
    return redirect(reverse('manage_staff'))


def delete_student(request, student_id):
    admin_course = get_admin_course(request)
    student_user = get_object_or_404(CustomUser, student__id=student_id)
    student = student_user.student
    
    # Course admin can only delete students from their own course
    if admin_course and student.course != admin_course:
        messages.error(request, "You do not have permission to delete students from another course.")
        return redirect(reverse('manage_student'))
    
    log_activity(request, 'DELETE_STUDENT', 'Students', f"Deleted student ID {student_id}.")
    student_user.delete()
    messages.success(request, "Student deleted successfully!")
    return redirect(reverse('manage_student'))


def delete_course(request, course_id):
    admin_course = get_admin_course(request)
    course = get_object_or_404(Course, id=course_id)
    
    # Course admin can only delete their own course
    if admin_course and course.id != admin_course.id:
        messages.error(request, "You do not have permission to delete other courses.")
        return redirect(reverse('manage_course'))
    
    try:
        log_activity(request, 'DELETE_COURSE', 'Courses', f"Deleted course {course.name} (ID {course_id}).")
        course.delete()
        messages.success(request, "Course deleted successfully!")
    except Exception:
        messages.error(
            request, "Sorry, some students are assigned to this course already. Kindly change the affected student course and try again")
    return redirect(reverse('manage_course'))


def delete_subject(request, subject_id):
    admin_course = get_admin_course(request)
    subject = get_object_or_404(Subject, id=subject_id)
    
    # Course admin can only delete subjects from their own course
    if admin_course and subject.course != admin_course:
        messages.error(request, "You do not have permission to delete subjects from another course.")
        return redirect(reverse('manage_subject'))
    
    log_activity(request, 'DELETE_SUBJECT', 'Subjects', f"Deleted subject {subject.name} (ID {subject_id}).")
    subject.delete()
    messages.success(request, "Subject deleted successfully!")
    return redirect(reverse('manage_subject'))


def delete_session(request, session_id):
    session = get_object_or_404(Session, id=session_id)
    try:
        log_activity(request, 'DELETE_SESSION', 'Sessions', f"Deleted session ID {session_id}.")
        session.delete()
        messages.success(request, "Session deleted successfully!")
    except Exception:
        messages.error(
            request, "There are students assigned to this session. Please move them to another session.")
    return redirect(reverse('manage_session'))


# Library Management (HOD)
def manage_books(request):
    admin_course = get_admin_course(request)
    books = Book.objects.all()
    if admin_course:
        books = books.filter(course=admin_course)
    context = {
        'books': books,
        'page_title': 'Manage Books'
    }
    return render(request, "hod_template/manage_books.html", context)


def edit_book(request, book_id):
    admin_course = get_admin_course(request)
    book = get_object_or_404(Book, id=book_id)
    
    # Course admin can only edit books from their own course
    if admin_course and book.course != admin_course:
        messages.error(request, "You do not have permission to edit books from another course.")
        return redirect(reverse('manage_books'))
    
    form = BookForm(request.POST or None, instance=book)
    if admin_course:
        form.fields['course'].queryset = Course.objects.filter(id=admin_course.id)
        form.fields['subject'].queryset = Subject.objects.filter(course=admin_course)
    context = {
        'form': form,
        'book_id': book_id,
        'page_title': 'Edit Book'
    }
    if request.method == 'POST':
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Book updated successfully!")
            except Exception as e:
                messages.error(request, "Could not update book: " + str(e))
        else:
            messages.error(request, "Please fill form properly")
    return render(request, 'hod_template/edit_book_template.html', context)


def delete_book(request, book_id):
    admin_course = get_admin_course(request)
    book = get_object_or_404(Book, id=book_id)
    
    # Course admin can only delete books from their own course
    if admin_course and book.course != admin_course:
        messages.error(request, "You do not have permission to delete books from another course.")
        return redirect(reverse('manage_books'))
    
    try:
        log_activity(request, 'DELETE_BOOK', 'Library', f"Deleted book {book.name} (ID {book_id}).")
        book.delete()
        messages.success(request, "Book deleted successfully!")
    except Exception:
        messages.error(request, "Could not delete book. It may be currently issued.")
    return redirect(reverse('manage_books'))
