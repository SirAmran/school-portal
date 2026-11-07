from functools import wraps

from django.contrib.auth.mixins import AccessMixin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """
    Restricts a function-based view to one or more roles.

        @role_required("SUPER_ADMIN")
        def manage_students(request): ...

        @role_required("STUDENT", "PARENT")
        def view_results(request): ...
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.role not in allowed_roles and not request.user.is_superuser:
                raise PermissionDenied("You do not have permission to access this page.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


class RoleRequiredMixin(AccessMixin):
    """
    Class-based view equivalent of @role_required.

        class ManageStudentsView(RoleRequiredMixin, ListView):
            allowed_roles = ["SUPER_ADMIN"]
    """

    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if request.user.role not in self.allowed_roles and not request.user.is_superuser:
            raise PermissionDenied("You do not have permission to access this page.")
        return super().dispatch(request, *args, **kwargs)


def redirect_authenticated_user(view_func):
    """If an already-logged-in user hits /login/, bounce them to their dashboard."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:dashboard_redirect")
        return view_func(request, *args, **kwargs)

    return _wrapped
