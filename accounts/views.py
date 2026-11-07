from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from audit_logs.models import AuditLog
from audit_logs.utils import log_action

from .forms import ChangePasswordForm, ForgotPasswordForm, LoginForm, ProfileForm, SetNewPasswordForm
from .models import PasswordResetToken, User
from .rbac import redirect_authenticated_user, role_required


@redirect_authenticated_user
def login_view(request):
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)  # fires user_logged_in signal -> audit log
            if user.must_change_password:
                messages.info(request, "For your security, please set a new password.")
                return redirect("accounts:change_password")
            return redirect("accounts:dashboard_redirect")
        # Invalid credentials: AuthenticationForm's authenticate() call already
        # fired user_login_failed -> audit log picked it up.
        messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm(request)
    return render(request, "accounts/login.html", {"form": form})


@login_required
def logout_view(request):
    auth_logout(request)  # fires user_logged_out signal -> audit log
    messages.success(request, "You have been logged out.")
    return redirect("accounts:login")


@redirect_authenticated_user
def forgot_password_view(request):
    if request.method == "POST":
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            user = User.objects.filter(email__iexact=email, is_active_account=True).first()
            if user:
                token = PasswordResetToken.objects.create(
                    user=user, expires_at=timezone.now() + timedelta(hours=1)
                )
                reset_url = request.build_absolute_uri(
                    reverse("accounts:reset_password", args=[token.token])
                )
                send_mail(
                    subject="Reset your Secondary School Portal password",
                    message=(
                        f"Hello {user.get_full_name() or user.username},\n\n"
                        "Click the link below to reset your password. This link expires in 1 hour.\n\n"
                        f"{reset_url}\n\n"
                        "If you did not request this, you can safely ignore this email."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
            # Always show the same message whether or not the email matched an
            # account, so we don't leak which emails are registered.
            messages.success(
                request,
                "If an account with that email exists, a reset link has been sent.",
            )
            return redirect("accounts:login")
    else:
        form = ForgotPasswordForm()
    return render(request, "accounts/forgot_password.html", {"form": form})


@redirect_authenticated_user
def reset_password_view(request, token):
    reset_token = get_object_or_404(PasswordResetToken, token=token)

    if reset_token.used or reset_token.expires_at < timezone.now():
        messages.error(request, "This password reset link is invalid or has expired.")
        return redirect("accounts:forgot_password")

    if request.method == "POST":
        form = SetNewPasswordForm(request.POST)
        if form.is_valid():
            user = reset_token.user
            user.set_password(form.cleaned_data["new_password1"])
            user.must_change_password = False
            user.save(update_fields=["password", "must_change_password"])
            reset_token.used = True
            reset_token.save(update_fields=["used"])
            log_action(
                AuditLog.Action.PASSWORD_CHANGE,
                user=user,
                request=request,
                description="Password reset via email link",
            )
            messages.success(request, "Your password has been reset. You can now log in.")
            return redirect("accounts:login")
    else:
        form = SetNewPasswordForm()
    return render(request, "accounts/reset_password.html", {"form": form})


@login_required
def change_password_view(request):
    if request.method == "POST":
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            request.user.set_password(form.cleaned_data["new_password1"])
            request.user.must_change_password = False
            request.user.save(update_fields=["password", "must_change_password"])
            update_session_auth_hash(request, request.user)  # keep the user logged in
            log_action(
                AuditLog.Action.PASSWORD_CHANGE,
                user=request.user,
                request=request,
                description="Password changed from account settings",
            )
            messages.success(request, "Your password has been updated.")
            return redirect("accounts:dashboard_redirect")
    else:
        form = ChangePasswordForm(request.user)
    return render(request, "accounts/change_password.html", {"form": form})


@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def dashboard_redirect_view(request):
    """Sends each role to its own dashboard right after login."""
    role_routes = {
        User.Role.SUPER_ADMIN: "accounts:dashboard_super_admin",
        User.Role.TEACHER: "accounts:dashboard_teacher",
        User.Role.STUDENT: "accounts:dashboard_student",
        User.Role.PARENT: "accounts:dashboard_parent",
    }
    if request.user.is_superuser and request.user.role not in role_routes:
        return redirect("accounts:dashboard_super_admin")
    target = role_routes.get(request.user.role)
    if not target:
        messages.error(request, "Your account has no role assigned. Contact the administrator.")
        return redirect("accounts:login")
    return redirect(target)


# --- Placeholder dashboards -------------------------------------------------
# Each of these becomes a full module in its own phase (3-7). For now they
# confirm login + RBAC routing works, and give every role a landing page.

@role_required(User.Role.SUPER_ADMIN)
def dashboard_super_admin(request):
    return render(request, "accounts/dashboards/super_admin.html")


@role_required(User.Role.TEACHER)
def dashboard_teacher(request):
    from academics.models import SubjectAssignment
    from announcements.models import Announcement
    from assignments.models import Assignment

    teacher = getattr(request.user, "teacher_profile", None)
    context = {"teacher": teacher}

    if teacher is not None:
        context["assignments_taught"] = (
            SubjectAssignment.objects.filter(teacher=teacher)
            .select_related("subject", "school_class")
            .order_by("school_class__name")
        )
        context["recent_assignments"] = (
            Assignment.objects.filter(teacher=teacher)
            .select_related("subject", "school_class")
            .order_by("-created_at")[:5]
        )
        context["recent_announcements"] = (
            Announcement.objects.filter(posted_by=request.user).order_by("-posted_at")[:5]
        )

    return render(request, "accounts/dashboards/teacher.html", context)


@role_required(User.Role.STUDENT)
def dashboard_student(request):
    from django.utils import timezone

    from announcements.models import Announcement
    from assignments.models import Assignment
    from finance.models import Fee
    from results.models import Result

    student = getattr(request.user, "student_profile", None)
    context = {"student": student}

    if student is not None:
        fees = Fee.objects.filter(student=student)
        if student.current_session:
            fees = fees.filter(session=student.current_session)
        total_due = sum(f.amount_due for f in fees)
        total_paid = sum(f.amount_paid for f in fees)
        context["fee_summary"] = {
            "total_due": total_due,
            "total_paid": total_paid,
            "outstanding": total_due - total_paid,
        }

        context["recent_results"] = (
            Result.objects.filter(student=student, status=Result.ResultStatus.APPROVED)
            .select_related("subject", "term")
            .order_by("-created_at")[:5]
        )

        if student.current_class:
            context["upcoming_assignments"] = (
                Assignment.objects.filter(
                    school_class=student.current_class, deadline__gte=timezone.now()
                )
                .select_related("subject")
                .order_by("deadline")[:5]
            )
        else:
            context["upcoming_assignments"] = []

        from django.db.models import Q
        context["announcements"] = Announcement.objects.filter(
            Q(audience=Announcement.Audience.ALL) | Q(audience=Announcement.Audience.STUDENTS)
        ).filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gte=timezone.now())
        ).order_by("-posted_at")[:5]

    return render(request, "accounts/dashboards/student.html", context)


@role_required(User.Role.PARENT)
def dashboard_parent(request):
    parent = getattr(request.user, "parent_profile", None)
    context = {"parent": parent}
    if parent is not None:
        context["children"] = parent.children.select_related("user", "current_class", "current_session").all()
    return render(request, "accounts/dashboards/parent.html", context)
