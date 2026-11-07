from collections import defaultdict

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect, render

from accounts.rbac import role_required
from accounts.models import User
from results.models import ClassAverage, Result
from studentid.models import StudentIDCard

from .forms import StudentAddressForm, StudentContactForm


@role_required(User.Role.STUDENT)
def profile_view(request):
    student = getattr(request.user, "student_profile", None)
    if student is None:
        messages.error(request, "No student profile is linked to this account. Contact the administrator.")
        return redirect("accounts:dashboard_redirect")

    if request.method == "POST":
        contact_form = StudentContactForm(request.POST, request.FILES, instance=request.user)
        address_form = StudentAddressForm(request.POST, instance=student)
        if contact_form.is_valid() and address_form.is_valid():
            contact_form.save()
            address_form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("students:profile")
    else:
        contact_form = StudentContactForm(instance=request.user)
        address_form = StudentAddressForm(instance=student)

    return render(request, "students/profile.html", {
        "student": student,
        "contact_form": contact_form,
        "address_form": address_form,
    })


@role_required(User.Role.STUDENT)
def id_card_view(request):
    student = getattr(request.user, "student_profile", None)
    if student is None:
        messages.error(request, "No student profile is linked to this account. Contact the administrator.")
        return redirect("accounts:dashboard_redirect")

    if not student.current_session:
        messages.warning(request, "Your ID card can't be generated yet - no academic session is assigned to your profile.")
        return redirect("students:profile")

    id_card, _created = StudentIDCard.objects.get_or_create(
        student=student,
        defaults={"session": student.current_session},
    )
    return render(request, "students/id_card.html", {"student": student, "id_card": id_card})


@role_required(User.Role.STUDENT)
def id_card_pdf_view(request):
    student = getattr(request.user, "student_profile", None)
    if student is None or not student.current_session:
        messages.error(request, "Your ID card can't be generated yet.")
        return redirect("students:profile")

    id_card, _created = StudentIDCard.objects.get_or_create(
        student=student,
        defaults={"session": student.current_session},
    )

    from .pdf import render_id_card_pdf
    pdf_bytes = render_id_card_pdf(student, id_card)

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{student.admission_number}_id_card.pdf"'
    return response


@role_required(User.Role.STUDENT)
def my_fees_view(request):
    student = getattr(request.user, "student_profile", None)
    if student is None:
        messages.error(request, "No student profile is linked to this account. Contact the administrator.")
        return redirect("accounts:dashboard_redirect")

    from finance.models import Fee

    fees = (
        Fee.objects.filter(student=student)
        .select_related("category", "session", "term")
        .prefetch_related("payments")
        .order_by("-session__start_date", "-term__start_date")
    )
    total_due = sum(f.amount_due for f in fees)
    total_paid = sum(f.amount_paid for f in fees)

    return render(request, "students/my_fees.html", {
        "student": student, "fees": fees,
        "total_due": total_due, "total_paid": total_paid, "total_outstanding": total_due - total_paid,
    })


@role_required(User.Role.STUDENT)
def academic_history_view(request):
    student = getattr(request.user, "student_profile", None)
    if student is None:
        messages.error(request, "No student profile is linked to this account. Contact the administrator.")
        return redirect("accounts:dashboard_redirect")

    results = (
        Result.objects.filter(student=student, status=Result.ResultStatus.APPROVED)
        .select_related("subject", "session", "term")
        .order_by("session__start_date", "term__start_date", "subject__name")
    )

    # Group results by (session, term) so the template can render one
    # report-style table per term, most recent first.
    grouped = defaultdict(list)
    for result in results:
        grouped[(result.session, result.term)].append(result)

    terms_overview = []
    for (session, term), term_results in grouped.items():
        total = sum(r.total_score for r in term_results)
        average = round(total / len(term_results), 2) if term_results else 0
        class_average = ClassAverage.objects.filter(student=student, session=session, term=term).first()
        terms_overview.append({
            "session": session,
            "term": term,
            "results": term_results,
            "average": average,
            "overall_position": class_average.overall_position if class_average else None,
        })

    # Most recent term first
    terms_overview.sort(key=lambda t: (t["session"].start_date, t["term"].start_date), reverse=True)

    return render(request, "students/academic_history.html", {
        "student": student,
        "terms_overview": terms_overview,
    })
