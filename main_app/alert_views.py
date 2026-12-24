from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

from .hod_views import get_admin_course
from .models import PredictiveAlert, Student, CustomUser


@login_required
def admin_alerts_dashboard(request):
    """
    Admin dashboard to view and manage predictive alerts.
    """
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    admin_course = get_admin_course(request)
    
    # Get filter parameters
    alert_type = request.GET.get('alert_type', '')
    severity = request.GET.get('severity', '')
    status = request.GET.get('status', 'active')
    
    # Base queryset
    alerts = PredictiveAlert.objects.select_related('student__admin', 'student__course', 'subject').all()
    
    # Apply course filter for course admins
    if admin_course:
        alerts = alerts.filter(student__course=admin_course)
    
    # Apply filters
    if alert_type:
        alerts = alerts.filter(alert_type=alert_type)
    if severity:
        alerts = alerts.filter(severity=severity)
    if status:
        alerts = alerts.filter(status=status)
    
    # Get statistics
    from .alert_engine import PredictiveAlertEngine
    engine = PredictiveAlertEngine()
    stats = engine.get_alert_stats(course=admin_course)
    
    context = {
        'alerts': alerts,
        'stats': stats,
        'alert_type': alert_type,
        'severity': severity,
        'status': status,
        'page_title': 'Predictive Alerts Dashboard',
        'admin_course': admin_course,
    }
    return render(request, 'hod_template/alerts_dashboard.html', context)


@login_required
def run_alert_analysis(request):
    """
    Trigger alert analysis manually.
    """
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    admin_course = get_admin_course(request)
    
    from .alert_engine import PredictiveAlertEngine
    engine = PredictiveAlertEngine()
    result = engine.analyze_all_students(course=admin_course)
    
    messages.success(
        request, 
        f"Analysis complete! Created {result['alerts_created']} new alerts, "
        f"updated {result['alerts_updated']} existing alerts. "
        f"Analyzed {result['total_students_analyzed']} students."
    )
    
    return redirect('admin_alerts_dashboard')


@login_required
def acknowledge_alert(request, alert_id):
    """
    Acknowledge an alert.
    """
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    alert = get_object_or_404(PredictiveAlert, id=alert_id)
    
    # Course admin check
    admin_course = get_admin_course(request)
    if admin_course and alert.student.course != admin_course:
        messages.error(request, "You do not have permission to acknowledge this alert.")
        return redirect('admin_alerts_dashboard')
    
    alert.status = 'acknowledged'
    alert.acknowledged_by = request.user
    alert.acknowledged_at = timezone.now()
    alert.save()
    
    messages.success(request, "Alert acknowledged successfully.")
    return redirect('admin_alerts_dashboard')


@login_required
def resolve_alert(request, alert_id):
    """
    Mark an alert as resolved.
    """
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    alert = get_object_or_404(PredictiveAlert, id=alert_id)
    
    # Course admin check
    admin_course = get_admin_course(request)
    if admin_course and alert.student.course != admin_course:
        messages.error(request, "You do not have permission to resolve this alert.")
        return redirect('admin_alerts_dashboard')
    
    alert.status = 'resolved'
    alert.save()
    
    messages.success(request, "Alert marked as resolved.")
    return redirect('admin_alerts_dashboard')


@login_required
def dismiss_alert(request, alert_id):
    """
    Dismiss an alert.
    """
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    alert = get_object_or_404(PredictiveAlert, id=alert_id)
    
    # Course admin check
    admin_course = get_admin_course(request)
    if admin_course and alert.student.course != admin_course:
        messages.error(request, "You do not have permission to dismiss this alert.")
        return redirect('admin_alerts_dashboard')
    
    alert.status = 'dismissed'
    alert.save()
    
    messages.success(request, "Alert dismissed.")
    return redirect('admin_alerts_dashboard')


@login_required
def student_alerts(request):
    """
    Student view to see their own alerts.
    """
    if request.user.user_type != '3':
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    try:
        student = request.user.student
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect('student_home')
    
    alerts = PredictiveAlert.objects.filter(
        student=student,
        status__in=['active', 'acknowledged']
    ).select_related('subject')
    
    context = {
        'alerts': alerts,
        'page_title': 'My Alerts',
        'total_alerts': alerts.count(),
        'critical_count': alerts.filter(severity='critical').count(),
        'high_count': alerts.filter(severity='high').count(),
    }
    return render(request, 'student_template/student_alerts.html', context)


@login_required
def alert_detail(request, alert_id):
    """
    View alert details.
    """
    alert = get_object_or_404(PredictiveAlert, id=alert_id)
    
    # Permission checks
    if request.user.user_type == '3':
        # Students can only see their own alerts
        if alert.student.admin != request.user:
            messages.error(request, "Access denied.")
            return redirect('student_home')
        template = 'student_template/alert_detail.html'
    elif request.user.user_type == '1':
        # Admin check
        admin_course = get_admin_course(request)
        if admin_course and alert.student.course != admin_course:
            messages.error(request, "You do not have permission to view this alert.")
            return redirect('admin_alerts_dashboard')
        template = 'hod_template/alert_detail.html'
    else:
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    context = {
        'alert': alert,
        'page_title': f'Alert: {alert.title}',
    }
    return render(request, template, context)


@csrf_exempt
@login_required
def api_alert_stats(request):
    """
    API endpoint for alert statistics (for charts/dashboard widgets).
    """
    if request.user.user_type != '1':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    admin_course = get_admin_course(request)
    from .alert_engine import PredictiveAlertEngine
    engine = PredictiveAlertEngine()
    stats = engine.get_alert_stats(course=admin_course)
    
    return JsonResponse({
        'success': True,
        'data': stats
    })


@login_required
def alerts_by_student(request, student_id):
    """
    View all alerts for a specific student.
    """
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')
    
    student = get_object_or_404(Student, id=student_id)
    
    # Course admin check
    admin_course = get_admin_course(request)
    if admin_course and student.course != admin_course:
        messages.error(request, "You do not have permission to view this student's alerts.")
        return redirect('admin_alerts_dashboard')
    
    alerts = PredictiveAlert.objects.filter(student=student).select_related('subject')
    
    context = {
        'student': student,
        'alerts': alerts,
        'page_title': f'Alerts - {student.admin.first_name} {student.admin.last_name}',
    }
    return render(request, 'hod_template/student_alerts_detail.html', context)
