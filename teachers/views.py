from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from academics.models import SubjectAssignment
from accounts.models import Student, User
from accounts.rbac import role_required
from announcements.models import Announcement
from assignments.models import Assignment, AssignmentSubmission, Note
from audit_logs.models import AuditLog
from audit_logs.utils import log_action
from results.models import Result

from .forms import AssignmentForm, NoteForm, SubmissionReviewForm, TeacherAnnouncementForm


def _teacher_or_redirect(request):
    teacher = getattr(request.user, "teacher_profile", None)
    if teacher is None:
        messages.error(request, "No teacher profile is linked to this account. Contact the administrator.")
        return None
    return teacher


@role_required(User.Role.TEACHER)
def my_classes_view(request):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    assignments = (
        SubjectAssignment.objects.filter(teacher=teacher)
        .select_related("subject", "school_class", "session")
        .order_by("school_class__name", "subject__name")
    )
    from academics.models import Term
    for a in assignments:
        terms = Term.objects.filter(session=a.session)
        a.report_term = terms.filter(is_current=True).first() or terms.first()

    return render(request, "teachers/my_classes.html", {"assignments": assignments})


@role_required(User.Role.TEACHER)
def class_roster_view(request, class_id):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    # Only allow viewing rosters for classes this teacher is actually assigned to
    assignment = SubjectAssignment.objects.filter(teacher=teacher, school_class_id=class_id).select_related("school_class").first()
    if assignment is None:
        messages.error(request, "You are not assigned to this class.")
        return redirect("teachers:my_classes")

    students = Student.objects.filter(current_class_id=class_id).select_related("user").order_by("user__first_name")

    q = request.GET.get("q", "").strip()
    if q:
        from django.db.models import Q
        students = students.filter(
            Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(admission_number__icontains=q)
        )

    return render(request, "teachers/class_roster.html", {
        "school_class": assignment.school_class,
        "students": students,
        "q": q,
    })


@role_required(User.Role.TEACHER)
def notes_list_view(request):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    notes = Note.objects.filter(teacher=teacher).select_related("subject", "school_class").order_by("-uploaded_at")

    q = request.GET.get("q", "").strip()
    if q:
        notes = notes.filter(title__icontains=q)

    from django.core.paginator import Paginator
    page_obj = Paginator(notes, 15).get_page(request.GET.get("page"))

    return render(request, "teachers/notes_list.html", {"page_obj": page_obj, "q": q})


@role_required(User.Role.TEACHER)
def notes_upload_view(request):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    if request.method == "POST":
        form = NoteForm(request.POST, request.FILES, teacher=teacher)
        if form.is_valid():
            note = form.save(commit=False)
            note.teacher = teacher
            note.save()
            log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                       description=f"Uploaded note '{note.title}'", model_name="Note", object_id=note.pk)
            messages.success(request, "Note uploaded.")
            return redirect("teachers:notes_list")
    else:
        form = NoteForm(teacher=teacher)

    return render(request, "teachers/notes_upload.html", {"form": form})


@role_required(User.Role.TEACHER)
def notes_delete_view(request, note_id):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    note = get_object_or_404(Note, pk=note_id, teacher=teacher)
    if request.method == "POST":
        title = note.title
        note.delete()
        log_action(AuditLog.Action.DELETE, user=request.user, request=request,
                   description=f"Deleted note '{title}'", model_name="Note", object_id=note_id)
        messages.success(request, "Note deleted.")
        return redirect("teachers:notes_list")
    return render(request, "teachers/confirm_delete.html", {"object": note, "cancel_url": "teachers:notes_list"})


@role_required(User.Role.TEACHER)
def assignments_list_view(request):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    assignments = (
        Assignment.objects.filter(teacher=teacher)
        .select_related("subject", "school_class")
        .order_by("-created_at")
    )

    q = request.GET.get("q", "").strip()
    if q:
        assignments = assignments.filter(title__icontains=q)

    from django.core.paginator import Paginator
    page_obj = Paginator(assignments, 15).get_page(request.GET.get("page"))
    # Attach submission counts for quick review-queue visibility
    for a in page_obj.object_list:
        a.submission_count = a.submissions.count()

    return render(request, "teachers/assignments_list.html", {"page_obj": page_obj, "q": q})


@role_required(User.Role.TEACHER)
def assignments_create_view(request):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    if request.method == "POST":
        form = AssignmentForm(request.POST, request.FILES, teacher=teacher)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.teacher = teacher
            assignment.save()
            log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                       description=f"Created assignment '{assignment.title}'",
                       model_name="Assignment", object_id=assignment.pk)
            messages.success(request, "Assignment created.")
            return redirect("teachers:assignments_list")
    else:
        form = AssignmentForm(teacher=teacher)

    return render(request, "teachers/assignments_create.html", {"form": form})


@role_required(User.Role.TEACHER)
def assignment_submissions_view(request, assignment_id):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    assignment = get_object_or_404(Assignment, pk=assignment_id, teacher=teacher)
    submissions = assignment.submissions.select_related("student__user").order_by("-submitted_at")
    return render(request, "teachers/assignment_submissions.html", {
        "assignment": assignment, "submissions": submissions,
    })


@role_required(User.Role.TEACHER)
def submission_grade_view(request, submission_id):
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    submission = get_object_or_404(
        AssignmentSubmission, pk=submission_id, assignment__teacher=teacher
    )
    if request.method == "POST":
        form = SubmissionReviewForm(request.POST, instance=submission)
        if form.is_valid():
            form.save()
            log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                       description=f"Graded submission for '{submission.assignment.title}'",
                       model_name="AssignmentSubmission", object_id=submission.pk)
            messages.success(request, "Feedback saved.")
            return redirect("teachers:assignment_submissions", assignment_id=submission.assignment_id)
    else:
        form = SubmissionReviewForm(instance=submission)

    return render(request, "teachers/submission_grade.html", {"form": form, "submission": submission})


@role_required(User.Role.TEACHER)
def announcements_list_view(request):
    teacher_user = request.user
    announcements = Announcement.objects.filter(posted_by=teacher_user).order_by("-posted_at")
    return render(request, "teachers/announcements_list.html", {"announcements": announcements})


@role_required(User.Role.TEACHER)
def announcements_create_view(request):
    if request.method == "POST":
        form = TeacherAnnouncementForm(request.POST, request.FILES)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.posted_by = request.user
            announcement.save()
            log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                       description=f"Posted announcement '{announcement.title}'",
                       model_name="Announcement", object_id=announcement.pk)
            messages.success(request, "Announcement posted.")
            return redirect("teachers:announcements_list")
    else:
        form = TeacherAnnouncementForm()

    return render(request, "teachers/announcements_create.html", {"form": form})


@role_required(User.Role.TEACHER)
def subject_report_view(request, assignment_id):
    """
    A simple read-only performance summary for one of the teacher's own
    subject+class assignments: every recorded Result for that subject/class,
    most recent term first, with the class average shown per term. This is
    not the full report card (that's the Phase 8 PDF module) - it's a quick
    in-browser view for a teacher to sanity-check their own subject's scores.
    """
    teacher = _teacher_or_redirect(request)
    if teacher is None:
        return redirect("accounts:dashboard_redirect")

    assignment = get_object_or_404(SubjectAssignment, pk=assignment_id, teacher=teacher)
    results = (
        Result.objects.filter(subject=assignment.subject, school_class=assignment.school_class)
        .select_related("student__user", "term", "session")
        .order_by("-session__start_date", "-term__start_date", "student__user__first_name")
    )
    average = round(sum(r.total_score for r in results) / len(results), 2) if results else 0

    return render(request, "teachers/subject_report.html", {
        "assignment": assignment, "results": results, "average": average,
    })
