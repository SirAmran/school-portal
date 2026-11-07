from django.contrib import admin

from .models import Assignment, AssignmentSubmission, Note


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "school_class", "teacher", "deadline")
    list_filter = ("subject", "school_class")


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = ("assignment", "student", "submitted_at", "is_late", "grade")
    list_filter = ("is_late",)


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "school_class", "teacher", "uploaded_at")
    list_filter = ("subject", "school_class")
