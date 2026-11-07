from django.db import models


class FeeCategory(models.Model):
    """Tuition, Examination, Registration, Uniform, Other Charges."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Fee Categories"

    def __str__(self):
        return self.name


class Fee(models.Model):
    """An invoice: how much a student owes for a category, in a given term."""

    student = models.ForeignKey("accounts.Student", on_delete=models.CASCADE, related_name="fees")
    category = models.ForeignKey(FeeCategory, on_delete=models.PROTECT, related_name="fees")
    session = models.ForeignKey("academics.AcademicSession", on_delete=models.CASCADE)
    term = models.ForeignKey("academics.Term", on_delete=models.CASCADE)
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField(null=True, blank=True)

    class Meta:
        unique_together = ("student", "category", "session", "term")

    @property
    def amount_paid(self):
        return sum(p.amount for p in self.payments.all())

    @property
    def outstanding_balance(self):
        return self.amount_due - self.amount_paid

    def __str__(self):
        return f"{self.student} - {self.category} ({self.term})"


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        CARD = "CARD", "Card"
        ONLINE = "ONLINE", "Online Payment"

    fee = models.ForeignKey(Fee, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH)
    reference = models.CharField(max_length=100, blank=True, unique=True, null=True)
    recorded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, related_name="recorded_payments"
    )
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at"]

    def __str__(self):
        return f"{self.fee.student} paid {self.amount} for {self.fee.category}"
