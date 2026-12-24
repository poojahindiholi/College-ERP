"""
Audit Logger Utility for College ERP
Provides a centralized function to log user activities.
"""
from .models import AuditLog


def get_client_ip(request):
    """Extract client IP address from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_role(user):
    """Map CustomUser user_type to audit log role string."""
    if not user or not user.is_authenticated:
        return 'anonymous'
    type_map = {
        '1': 'admin',
        '2': 'faculty',
        '3': 'student',
        1: 'admin',
        2: 'faculty',
        3: 'student',
    }
    return type_map.get(user.user_type, 'anonymous')


def log_activity(request, action, module, description, user=None):
    """
    Insert a record into the audit_logs table.

    Parameters:
        request: Django HttpRequest object (to extract IP and user)
        action: str - one of AuditLog.ACTION_CHOICES keys
        module: str - one of AuditLog.MODULE_CHOICES keys
        description: str - detailed explanation
        user: CustomUser instance (optional, defaults to request.user)
    """
    try:
        actor = user or (request.user if request and hasattr(request, 'user') else None)
        ip = get_client_ip(request) if request else None
        role = get_user_role(actor)
        user_id_display = str(actor.id) if actor and actor.is_authenticated else 'anonymous'

        AuditLog.objects.create(
            user=actor if actor and actor.is_authenticated else None,
            user_id_display=user_id_display,
            user_role=role,
            action=action,
            module=module,
            description=description,
            ip_address=ip,
        )
    except Exception:
        # Fail silently so logging never breaks core functionality
        pass

