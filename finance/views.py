from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User
from accounts.rbac import role_required
from audit_logs.models import AuditLog
from audit_logs.utils import log_action

from .forms import FeeCategoryForm, FeeForm, PaymentForm
from .models import Fee, FeeCategory


@role_required(User.Role.SUPER_ADMIN)
def fee_list_view(request):
    fees = Fee.objects.select_related("student__user", "category", "session", "term").order_by("-id")

    q = request.GET.get("q", "").strip()
    if q:
        fees = fees.filter(student__admission_number__icontains=q) | fees.filter(
            student__user__first_name__icontains=q
        ) | fees.filter(student__user__last_name__icontains=q)

    category_id = request.GET.get("category")
    if category_id:
        fees = fees.filter(category_id=category_id)

    fees = fees.distinct()

    from django.core.paginator import Paginator
    page_obj = Paginator(fees, 20).get_page(request.GET.get("page"))

    return render(request, "finance/fee_list.html", {
        "page_obj": page_obj, "categories": FeeCategory.objects.all(), "q": q, "selected_category": category_id,
    })


@role_required(User.Role.SUPER_ADMIN)
def fee_create_view(request):
    if request.method == "POST":
        form = FeeForm(request.POST)
        if form.is_valid():
            fee = form.save()
            log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                       description=f"Created fee invoice for {fee.student} - {fee.category} ({fee.term})",
                       model_name="Fee", object_id=fee.pk)
            messages.success(request, "Fee invoice created.")
            return redirect("finance:fee_detail", fee_id=fee.pk)
    else:
        form = FeeForm()

    return render(request, "finance/fee_create.html", {"form": form})


@role_required(User.Role.SUPER_ADMIN)
def fee_detail_view(request, fee_id):
    fee = get_object_or_404(Fee.objects.select_related("student__user", "category", "session", "term"), pk=fee_id)
    payments = fee.payments.order_by("-paid_at")

    if request.method == "POST":
        form = PaymentForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data["amount"]
            if amount > fee.outstanding_balance:
                messages.error(
                    request,
                    f"That payment (₦{amount}) is more than the outstanding balance (₦{fee.outstanding_balance}). "
                    "Adjust the amount or raise a new fee invoice for the extra."
                )
            else:
                payment = form.save(commit=False)
                payment.fee = fee
                payment.recorded_by = request.user
                payment.save()
                log_action(AuditLog.Action.PAYMENT_RECORDED, user=request.user, request=request,
                           description=f"Recorded payment of {payment.amount} for {fee.student} - {fee.category}",
                           model_name="Payment", object_id=payment.pk)

                from notifications.utils import notify
                notify(
                    fee.student.user,
                    title="Payment received",
                    message=f"₦{payment.amount} was recorded against your {fee.category.name} fee ({fee.term}).",
                    link="/students/fees/",
                )

                messages.success(request, "Payment recorded.")
                return redirect("finance:fee_detail", fee_id=fee.pk)
    else:
        form = PaymentForm()

    return render(request, "finance/fee_detail.html", {"fee": fee, "payments": payments, "form": form})


@role_required(User.Role.SUPER_ADMIN)
def fee_categories_view(request):
    if request.method == "POST":
        form = FeeCategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                       description=f"Created fee category '{category.name}'",
                       model_name="FeeCategory", object_id=category.pk)
            messages.success(request, "Fee category added.")
            return redirect("finance:fee_categories")
    else:
        form = FeeCategoryForm()

    categories = FeeCategory.objects.all().order_by("name")
    return render(request, "finance/fee_categories.html", {"categories": categories, "form": form})
