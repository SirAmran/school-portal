import io

import qrcode
from django.core.files.base import ContentFile
from django.db import models


class StudentIDCard(models.Model):
    student = models.OneToOneField(
        "accounts.Student", on_delete=models.CASCADE, related_name="id_card"
    )
    session = models.ForeignKey("academics.AcademicSession", on_delete=models.CASCADE)
    qr_code = models.ImageField(upload_to="id_cards/qr/", blank=True)
    issued_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField(null=True, blank=True)

    def generate_qr_code(self):
        """Encodes the admission number so it can be scanned at gates/exam halls."""
        qr_img = qrcode.make(self.student.admission_number)
        buffer = io.BytesIO()
        qr_img.save(buffer, format="PNG")
        filename = f"{self.student.admission_number}_qr.png"
        self.qr_code.save(filename, ContentFile(buffer.getvalue()), save=False)

    def save(self, *args, **kwargs):
        if not self.qr_code:
            self.generate_qr_code()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"ID Card - {self.student.admission_number}"
