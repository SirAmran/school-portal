from django.db import models
from django.core.exceptions import ValidationError


def validate_assignment_file(value):
    allowed = (".pdf", ".docx", ".png", ".jpg", ".jpeg")
    if not str(value.name).lower().endswith(allowed):
        raise ValidationError("Only PDF, DOCX, PNG or JPG files are allowed.")


class Assignment(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    subject = models.ForeignKey("academics.Subject", on_delete=models.CASCADE, related_name="assignments")
    school_class = models.ForeignKey("academics.SchoolClass", on_delete=models.CASCADE, related_name="assignments")
    teacher = models.ForeignKey("accounts.Teacher", on_delete=models.CASCADE, related_name="assignments")
    attachment = models.FileField(
        upload_to="assignments/", blank=True, null=True, validators=[validate_assignment_file]
    )
    deadline = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class AssignmentSubmission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey("accounts.Student", on_delete=models.CASCADE, related_name="assignment_submissions")
    file = models.FileField(upload_to="assignment_submissions/", validators=[validate_assignment_file])
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_late = models.BooleanField(default=False)
    grade = models.CharField(max_length=10, blank=True)
    teacher_feedback = models.TextField(blank=True)

    class Meta:
        unique_together = ("assignment", "student")
        ordering = ["-submitted_at"]

    def save(self, *args, **kwargs):
        if not self.pk:
            self.is_late = self.submitted_at is None and False
        super().save(*args, **kwargs)
        if self.assignment.deadline and self.submitted_at and self.submitted_at > self.assignment.deadline:
            if not self.is_late:
                self.is_late = True
                super().save(update_fields=["is_late"])

    def __str__(self):
        return f"{self.student} -> {self.assignment}"


class Note(models.Model):
    """Learning materials uploaded by teachers."""

    title = models.CharField(max_length=200)
    subject = models.ForeignKey("academics.Subject", on_delete=models.CASCADE, related_name="notes")
    school_class = models.ForeignKey("academics.SchoolClass", on_delete=models.CASCADE, related_name="notes")
    teacher = models.ForeignKey("accounts.Teacher", on_delete=models.CASCADE, related_name="notes")
    file = models.FileField(upload_to="notes/", validators=[validate_assignment_file])
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title
