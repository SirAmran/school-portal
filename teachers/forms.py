from django import forms

from academics.models import SchoolClass, Subject, SubjectAssignment
from announcements.models import Announcement
from assignments.models import Assignment, AssignmentSubmission, Note


def _assigned_choices(teacher):
    """
    A teacher may only create notes/assignments for (subject, class) pairs
    they're actually assigned to teach - pulled from SubjectAssignment.
    Returns the distinct subjects and classes involved, for form choices.
    """
    assignments = SubjectAssignment.objects.filter(teacher=teacher).select_related("subject", "school_class")
    subject_ids = assignments.values_list("subject_id", flat=True).distinct()
    class_ids = assignments.values_list("school_class_id", flat=True).distinct()
    return Subject.objects.filter(id__in=subject_ids), SchoolClass.objects.filter(id__in=class_ids)


class TeacherScopedForm(forms.ModelForm):
    """Base form that restricts subject/school_class dropdowns to a teacher's own assignments."""

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.teacher = teacher
        subjects, classes = _assigned_choices(teacher)
        if "subject" in self.fields:
            self.fields["subject"].queryset = subjects
        if "school_class" in self.fields:
            self.fields["school_class"].queryset = classes

    def clean(self):
        cleaned = super().clean()
        subject = cleaned.get("subject")
        school_class = cleaned.get("school_class")
        if subject and school_class and self.teacher:
            valid = SubjectAssignment.objects.filter(
                teacher=self.teacher, subject=subject, school_class=school_class
            ).exists()
            if not valid:
                raise forms.ValidationError(
                    "You are not assigned to teach this subject in this class."
                )
        return cleaned


class NoteForm(TeacherScopedForm):
    class Meta:
        model = Note
        fields = ["title", "subject", "school_class", "file"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "school_class": forms.Select(attrs={"class": "form-select"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class AssignmentForm(TeacherScopedForm):
    class Meta:
        model = Assignment
        fields = ["title", "description", "subject", "school_class", "attachment", "deadline"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "school_class": forms.Select(attrs={"class": "form-select"}),
            "attachment": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "deadline": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        }


class SubmissionReviewForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ["grade", "teacher_feedback"]
        widgets = {
            "grade": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. A, 8/10"}),
            "teacher_feedback": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class TeacherAnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "body", "audience", "attachment", "expiry_date"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "body": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "audience": forms.Select(attrs={"class": "form-select"}),
            "attachment": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "expiry_date": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Teachers post to students/parents/everyone, not to a "teachers-only" channel
        self.fields["audience"].choices = [
            (Announcement.Audience.ALL, "Everyone"),
            (Announcement.Audience.STUDENTS, "Students"),
            (Announcement.Audience.PARENTS, "Parents"),
        ]
