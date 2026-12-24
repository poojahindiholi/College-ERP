"""
Centralized course-based access control utilities for College ERP.

This module provides reusable helpers and decorators to enforce that
course-assigned admins can only view and manage data related to their
assigned course. Super admins can access all courses.
"""

from functools import wraps
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib import messages
from django.shortcuts import redirect


def get_admin_course(request):
    """
    Helper to get the course assigned to the current admin user.
    Returns None if:
      - User is not an admin (user_type != '1')
      - Admin has no course assigned
      - Admin is a super admin (is_super_admin=True)
    """
    if not request.user.is_authenticated:
        return None
    if str(request.user.user_type) != '1':
        return None
    try:
        admin = request.user.admin
        if admin.is_super_admin:
            return None
        return admin.course
    except Exception:
        return None


def is_course_admin(request):
    """Check if the current user is a course-assigned admin (not super admin)."""
    return get_admin_course(request) is not None


def course_permission_denied_message(request, redirect_url=None):
    """Helper to show permission denied message and optionally redirect."""
    messages.error(request, "You do not have permission to access data from another course.")
    if redirect_url:
        return redirect(redirect_url)
    return None


def course_admin_required(view_func):
    """
    Decorator for views that should be accessible only by course admins or super admins.
    This is a basic role check; for object-level course checks, use check_course_permission.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return HttpResponseForbidden("Authentication required.")
        if str(request.user.user_type) != '1':
            return HttpResponseForbidden("Admin access required.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def check_course_permission(request, course_obj, redirect_url=None):
    """
    Check if the current admin has permission to access data for the given course.
    
    Args:
        request: The current request
        course_obj: A Course instance or an object with a .course attribute
        redirect_url: Optional URL to redirect to if permission denied
    
    Returns:
        None if permission granted, or HttpResponse redirect if denied and redirect_url provided,
        or raises PermissionError if no redirect_url.
    """
    admin_course = get_admin_course(request)
    if admin_course is None:
        # Super admin or non-admin - allow
        return None
    
    # Get the course from the object
    target_course = getattr(course_obj, 'course', course_obj)
    
    if target_course != admin_course:
        if redirect_url:
            messages.error(request, "You do not have permission to access data from another course.")
            return redirect(redirect_url)
        raise PermissionError("Course access denied.")
    return None


def filter_queryset_by_course(queryset, course_field, request):
    """
    Filter a queryset by the admin's assigned course.
    
    Args:
        queryset: The queryset to filter
        course_field: The field path to filter on (e.g., 'course', 'student__course', 'subject__course')
        request: The current request
    
    Returns:
        Filtered queryset if admin has a course, otherwise original queryset.
    """
    admin_course = get_admin_course(request)
    if admin_course:
        return queryset.filter(**{course_field: admin_course})
    return queryset


def api_course_check(view_func):
    """
    Decorator for API views that checks if a course admin is accessing
    data for their own course. Expects the view to receive a student_id.
    """
    @wraps(view_func)
    def _wrapped_view(request, student_id, *args, **kwargs):
        from .models import Student
        
        user = request.user
        if not user.is_authenticated:
            return JsonResponse({
                "success": False,
                "message": "Authentication required."
            }, status=401)
        
        # Only check for course admins (user_type=1 with assigned course)
        if str(user.user_type) == '1':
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
        
        return view_func(request, student_id, *args, **kwargs)
    return _wrapped_view

