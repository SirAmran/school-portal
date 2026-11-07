from .models import AuditLog
from .utils import log_action


class AuditLogMiddleware:
    """
    Logs unauthorized-access attempts (403s raised by RBAC checks in
    accounts.rbac) so admins can see who tried to reach a page they don't
    have the role for. Login/logout/password-change events are logged via
    Django auth signals in accounts/signals.py, not here.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code == 403 and getattr(request, "user", None) and request.user.is_authenticated:
            log_action(
                AuditLog.Action.ACCESS_DENIED,
                user=request.user,
                request=request,
                description=f"Denied access to {request.path}",
            )
        return response
