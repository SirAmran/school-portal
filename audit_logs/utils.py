from .models import AuditLog


def get_client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_action(action, user=None, request=None, model_name="", object_id="", description=""):
    """
    Single entry point for writing an AuditLog row. Call this from views/
    signals instead of creating AuditLog objects directly, so every part
    of the app logs consistently.
    """
    AuditLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=str(object_id) if object_id else "",
        description=description,
        ip_address=get_client_ip(request),
    )
