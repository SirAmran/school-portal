from django.contrib import admin

from .models import Fee, FeeCategory, Payment


@admin.register(FeeCategory)
class FeeCategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(Fee)
class FeeAdmin(admin.ModelAdmin):
    list_display = ("student", "category", "session", "term", "amount_due", "amount_paid", "outstanding_balance")
    list_filter = ("category", "session", "term")
    search_fields = ("student__admission_number",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("fee", "amount", "method", "reference", "paid_at")
    list_filter = ("method",)
