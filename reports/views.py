import io
import zipfile

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect

from academics.models import SchoolClass, SubjectAssignment, Term
from accounts.models import User
from accounts.rbac import role_required

from .permissions import get_authorized_student
from .pdf import build_report_card_pdf, build_transcript_pdf


@login_required
def report_card_pdf_view(request, student_id, term_id):
    student, error = get_authorized_student(request, student_id)
    if student is None:
        messages.error(request, error)
        return redirect("accounts:dashboard_redirect")

    term = get_object_or_404(Term, pk=term_id)
    pdf_bytes = build_report_card_pdf(student, term)

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    filename = f"{student.admission_number}_report_card_{term.name}.pdf"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
def transcript_pdf_view(request, student_id):
    student, error = get_authorized_student(request, student_id)
    if student is None:
        messages.error(request, error)
        return redirect("accounts:dashboard_redirect")

    pdf_bytes = build_transcript_pdf(student)

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{student.admission_number}_transcript.pdf"'
    return response


@role_required(User.Role.TEACHER, User.Role.SUPER_ADMIN)
def class_report_cards_zip_view(request, class_id, term_id):
    """
    "Generate Class Reports" - bundles every student in a class's report
    card for one term into a single downloadable zip. Teachers may only
    do this for a class they're actually assigned to; Super Admin can do
    it for any class.
    """
    school_class = get_object_or_404(SchoolClass, pk=class_id)
    term = get_object_or_404(Term, pk=term_id)

    if request.user.role == User.Role.TEACHER:
        teacher = getattr(request.user, "teacher_profile", None)
        allowed = teacher and SubjectAssignment.objects.filter(teacher=teacher, school_class=school_class).exists()
        if not allowed:
            messages.error(request, "You are not assigned to this class.")
            return redirect("teachers:my_classes")

    from accounts.models import Student
    students = Student.objects.filter(current_class=school_class).select_related("user")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for student in students:
            pdf_bytes = build_report_card_pdf(student, term)
            zf.writestr(f"{student.admission_number}_report_card.pdf", pdf_bytes)

    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{school_class}_{term.name}_report_cards.zip"'
    return response
