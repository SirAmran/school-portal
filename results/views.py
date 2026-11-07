from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render

from academics.models import SubjectAssignment, Term
from accounts.models import Student, User
from accounts.rbac import role_required
from audit_logs.models import AuditLog
from audit_logs.utils import log_action

from .forms import ResultScoreFormSet
from .models import ClassAverage, Result


@role_required(User.Role.TEACHER)
def entry_view(request, assignment_id):
    """
    Bulk score-entry sheet: one row per student in the class, for the
    teacher's own subject assignment. Saving here always writes DRAFT
    results - nothing is visible to students/parents until a Super Admin
    approves it (see `approve_results` below).
    """
    teacher = getattr(request.user, "teacher_profile", None)
    if teacher is None:
        messages.error(request, "No teacher profile is linked to this account.")
        return redirect("accounts:dashboard_redirect")

    assignment = get_object_or_404(SubjectAssignment, pk=assignment_id, teacher=teacher)

    terms = Term.objects.filter(session=assignment.session).order_by("start_date")
    term_id = request.GET.get("term") or request.POST.get("term")
    term = None
    if term_id:
        term = terms.filter(pk=term_id).first()
    if term is None:
        term = terms.filter(is_current=True).first() or terms.first()

    if term is None:
        messages.warning(request, "No academic term exists for this session yet. Ask the administrator to create one.")
        return redirect("teachers:my_classes")

    students = Student.objects.filter(current_class=assignment.school_class).select_related("user").order_by("user__first_name")

    # Make sure every student in the class has a Result row to edit (created as DRAFT, all-zero)
    for student in students:
        Result.objects.get_or_create(
            student=student, subject=assignment.subject, school_class=assignment.school_class,
            session=assignment.session, term=term,
            defaults={"teacher": teacher, "status": Result.ResultStatus.DRAFT},
        )

    queryset = Result.objects.filter(
        subject=assignment.subject, school_class=assignment.school_class,
        session=assignment.session, term=term,
    ).select_related("student__user").order_by("student__user__first_name")

    if request.method == "POST":
        formset = ResultScoreFormSet(request.POST, queryset=queryset)
        if formset.is_valid():
            instances = formset.save(commit=False)
            for instance in instances:
                instance.teacher = teacher
                instance.save()

            action = request.POST.get("action")
            if action == "submit":
                queryset.update(status=Result.ResultStatus.SUBMITTED)
                log_action(AuditLog.Action.RESULT_SUBMIT, user=request.user, request=request,
                           description=f"Submitted {assignment.subject} results for {assignment.school_class}, {term}",
                           model_name="Result", object_id=assignment_id)
                messages.success(request, "Results submitted for admin approval.")
            else:
                messages.success(request, "Draft scores saved.")
            return redirect(f"/results/entry/{assignment_id}/?term={term.id}")
    else:
        formset = ResultScoreFormSet(queryset=queryset)

    rows = list(zip(formset.forms, queryset))

    return render(request, "results/entry.html", {
        "assignment": assignment, "term": term, "terms": terms,
        "formset": formset, "rows": rows,
    })


@staff_member_required
def approve_results(request, assignment_id, term_id):
    """
    Lightweight Super-Admin approval step: flips a subject/class/term's
    SUBMITTED results to APPROVED (making them visible to students/parents)
    and recomputes subject positions + the class's overall average/position.
    A fuller Super Admin module/dashboard can wrap this later; for now it's
    reachable by any staff/superuser account, matching how the admin panel
    already manages every other table.
    """
    assignment = get_object_or_404(SubjectAssignment, pk=assignment_id)
    term = get_object_or_404(Term, pk=term_id)

    if request.method == "POST":
        pending_qs = Result.objects.filter(
            subject=assignment.subject, school_class=assignment.school_class,
            session=assignment.session, term=term, status=Result.ResultStatus.SUBMITTED,
        )
        affected_users = [r.student.user for r in pending_qs.select_related("student__user")]
        updated = pending_qs.update(status=Result.ResultStatus.APPROVED)

        Result.recompute_positions(assignment.school_class, assignment.subject, assignment.session, term)
        ClassAverage.recompute_for_class(assignment.school_class, assignment.session, term)

        from notifications.utils import notify_many
        notify_many(
            affected_users,
            title=f"{assignment.subject.name} results approved",
            message=f"Your {term} results for {assignment.subject.name} are now available.",
            link="/students/academic-history/",
        )

        log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                   description=f"Approved {updated} results for {assignment.subject}/{assignment.school_class}/{term}",
                   model_name="Result", object_id=assignment_id)
        messages.success(request, f"Approved {updated} result(s) and recalculated positions.")
        return redirect("/admin/results/result/")

    pending = Result.objects.filter(
        subject=assignment.subject, school_class=assignment.school_class,
        session=assignment.session, term=term, status=Result.ResultStatus.SUBMITTED,
    ).select_related("student__user")

    return render(request, "results/approve.html", {"assignment": assignment, "term": term, "pending": pending})
