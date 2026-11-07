from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from academics.models import Attendance
from accounts.models import User
from accounts.rbac import role_required
from announcements.models import Announcement
from finance.models import Fee
from results.models import ClassAverage, Result


def _parent_or_none(request):
    return getattr(request.user, "parent_profile", None)


@role_required(User.Role.PARENT)
def children_list_view(request):
    parent = _parent_or_none(request)
    if parent is None:
        messages.error(request, "No parent profile is linked to this account. Contact the administrator.")
        return redirect("accounts:dashboard_redirect")

    children = parent.children.select_related("user", "current_class", "current_session").all()
    return render(request, "parents/children_list.html", {"children": children})


def _get_own_child_or_none(request, child_id):
    """Every child view is scoped to this parent's own children only - never another family's."""
    parent = _parent_or_none(request)
    if parent is None:
        return None, None
    child = parent.children.select_related("user", "current_class", "current_session").filter(pk=child_id).first()
    return parent, child


@role_required(User.Role.PARENT)
def child_detail_view(request, child_id):
    parent, child = _get_own_child_or_none(request, child_id)
    if parent is None:
        messages.error(request, "No parent profile is linked to this account. Contact the administrator.")
        return redirect("accounts:dashboard_redirect")
    if child is None:
        messages.error(request, "That student isn't linked to your parent account.")
        return redirect("parents:children_list")

    # Results: approved only, most recent term first, grouped for a report-style view
    results = (
        Result.objects.filter(student=child, status=Result.ResultStatus.APPROVED)
        .select_related("subject", "session", "term")
        .order_by("-session__start_date", "-term__start_date", "subject__name")
    )
    latest_term = results.first().term if results.exists() else None
    latest_session = results.first().session if results.exists() else None
    latest_term_results = [r for r in results if r.term_id == getattr(latest_term, "id", None)]
    latest_class_average = None
    if latest_term and latest_session:
        latest_class_average = ClassAverage.objects.filter(
            student=child, session=latest_session, term=latest_term
        ).first()

    # Fees
    fees = Fee.objects.filter(student=child).select_related("category", "session", "term").prefetch_related("payments")
    total_due = sum(f.amount_due for f in fees)
    total_paid = sum(f.amount_paid for f in fees)

    # Attendance summary (all recorded terms, plus a per-term breakdown)
    attendance_qs = Attendance.objects.filter(student=child)
    attendance_total = attendance_qs.count()
    attendance_present = attendance_qs.filter(status=Attendance.Status.PRESENT).count()
    attendance_rate = round((attendance_present / attendance_total) * 100, 1) if attendance_total else None

    # Announcements relevant to parents
    announcements = Announcement.objects.filter(
        Q(audience=Announcement.Audience.ALL) | Q(audience=Announcement.Audience.PARENTS)
    ).filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gte=timezone.now())
    ).order_by("-posted_at")[:5]

    return render(request, "parents/child_detail.html", {
        "child": child,
        "latest_term_results": latest_term_results,
        "latest_term": latest_term,
        "latest_class_average": latest_class_average,
        "all_results": results,
        "fee_summary": {"total_due": total_due, "total_paid": total_paid, "outstanding": total_due - total_paid},
        "fees": fees,
        "attendance_total": attendance_total,
        "attendance_present": attendance_present,
        "attendance_rate": attendance_rate,
        "announcements": announcements,
    })
