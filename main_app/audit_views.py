"""
Audit Log Dashboard Views
Provides admin-only access to view, filter, search, and export audit logs.
"""
import csv
from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.core.paginator import Paginator

from django.db.models import Q
from .models import AuditLog
from .audit_logger import log_activity


@login_required
def audit_logs_dashboard(request):
    """Admin-only audit log viewer with filters, search, and pagination."""
    if request.user.user_type != '1':
        messages.error(request, "Access denied. Only admins can view audit logs.")
        return redirect('home_page')

    logs = AuditLog.objects.all().select_related('user')

    # Filters
    role_filter = request.GET.get('role', '')
    module_filter = request.GET.get('module', '')
    action_filter = request.GET.get('action', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    search_query = request.GET.get('search', '')

    if role_filter:
        logs = logs.filter(user_role=role_filter)
    if module_filter:
        logs = logs.filter(module=module_filter)
    if action_filter:
        logs = logs.filter(action=action_filter)
    if date_from:
        try:
            df = datetime.strptime(date_from, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__gte=df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.strptime(date_to, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__lte=dt)
        except ValueError:
            pass
    if search_query:
        logs = logs.filter(
            Q(description__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(action__icontains=search_query) |
            Q(module__icontains=search_query)
        )

    # Pagination
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    # Distinct filter options for the UI
    role_choices = AuditLog.ROLE_CHOICES
    module_choices = AuditLog.MODULE_CHOICES
    action_choices = AuditLog.ACTION_CHOICES

    # Critical actions for highlighting
    critical_actions = {'DELETE_STUDENT', 'DELETE_STAFF', 'DELETE_COURSE', 'DELETE_SUBJECT',
                        'DELETE_SESSION', 'DELETE_MARKS', 'DELETE_BOOK', 'DELETE_EXAM'}

    context = {
        'page_title': 'Audit Logs',
        'page_obj': page_obj,
        'role_filter': role_filter,
        'module_filter': module_filter,
        'action_filter': action_filter,
        'date_from': date_from,
        'date_to': date_to,
        'search_query': search_query,
        'role_choices': role_choices,
        'module_choices': module_choices,
        'action_choices': action_choices,
        'critical_actions': critical_actions,
        'total_logs': logs.count(),
    }
    return render(request, 'hod_template/audit_logs.html', context)


@login_required
def export_audit_logs_csv(request):
    """Export filtered audit logs as CSV. Admin only."""
    if request.user.user_type != '1':
        messages.error(request, "Access denied.")
        return redirect('home_page')

    logs = AuditLog.objects.all().select_related('user')

    # Apply same filters as dashboard
    role_filter = request.GET.get('role', '')
    module_filter = request.GET.get('module', '')
    action_filter = request.GET.get('action', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    if role_filter:
        logs = logs.filter(user_role=role_filter)
    if module_filter:
        logs = logs.filter(module=module_filter)
    if action_filter:
        logs = logs.filter(action=action_filter)
    if date_from:
        try:
            df = datetime.strptime(date_from, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__gte=df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.strptime(date_to, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__lte=dt)
        except ValueError:
            pass

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="audit_logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID', 'User', 'Role', 'Action', 'Module', 'Description', 'IP Address', 'Timestamp'])

    for log in logs:
        user_name = f"{log.user.first_name} {log.user.last_name}" if log.user else 'System/Anonymous'
        writer.writerow([
            log.id,
            user_name,
            log.get_user_role_display(),
            log.get_action_display(),
            log.get_module_display(),
            log.description,
            log.ip_address or 'N/A',
            log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
        ])

    log_activity(request, 'OTHER', 'System', 'Exported audit logs to CSV.')
    return response

