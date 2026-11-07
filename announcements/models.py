from django.db import models
from django.utils import timezone


class Announcement(models.Model):
    class Audience(models.TextChoices):
        ALL = "ALL", "Everyone"
        STUDENTS = "STUDENTS", "Students"
        PARENTS = "PARENTS", "Parents"
        TEACHERS = "TEACHERS", "Teachers"

    title = models.CharField(max_length=200)
    body = models.TextField()
    audience = models.CharField(max_length=20, choices=Audience.choices, default=Audience.ALL)
    posted_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="announcements")
    attachment = models.FileField(upload_to="announcements/", blank=True, null=True)
    posted_at = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-posted_at"]

    @property
    def is_expired(self):
        return bool(self.expiry_date and self.expiry_date < timezone.now())

    def __str__(self):
        return self.title
