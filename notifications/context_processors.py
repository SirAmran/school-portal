def unread_notifications(request):
    """
    Makes `unread_notification_count` available in every template once the
    user is authenticated. Populated for real starting in Phase 2.
    """
    if getattr(request, "user", None) and request.user.is_authenticated:
        count = request.user.notifications.filter(is_read=False).count()
    else:
        count = 0
    return {"unread_notification_count": count}
