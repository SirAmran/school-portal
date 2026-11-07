from django.db import models


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = "CREATE", "Create"
        UPDATE = "UPDATE", "Update"
        DELETE = "DELETE", "Delete"
        LOGIN = "LOGIN", "Login"
        LOGOUT = "LOGOUT", "Logout"
        FAILED_LOGIN = "FAILED_LOGIN", "Failed Login"
        ACCESS_DENIED = "ACCESS_DENIED", "Access Denied"
        PASSWORD_CHANGE = "PASSWORD_CHANGE", "Password Change"
        RESULT_SUBMIT = "RESULT_SUBMIT", "Result Submitted"
        PAYMENT_RECORDED = "PAYMENT_RECORDED", "Payment Recorded"

    user = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, related_name="audit_logs"
    )
    action = models.CharField(max_length=30, choices=Action.choices)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [models.Index(fields=["-timestamp"]), models.Index(fields=["action"])]

    def __str__(self):
        return f"{self.action} by {self.user} at {self.timestamp}"
