from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from .models import Notification


@login_required
def notification_list_view(request):
    notifications = Notification.objects.filter(recipient=request.user).order_by("-created_at")
    paginator = Paginator(notifications, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "notifications/list.html", {"page_obj": page_obj})


@login_required
def mark_read_view(request, notification_id):
    notification = get_object_or_404(Notification, pk=notification_id, recipient=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    next_url = notification.link or "notifications:list"
    return redirect(next_url)


@login_required
def mark_all_read_view(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return redirect("notifications:list")
