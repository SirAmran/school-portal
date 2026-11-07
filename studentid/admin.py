from django.contrib import admin

from .models import StudentIDCard


@admin.register(StudentIDCard)
class StudentIDCardAdmin(admin.ModelAdmin):
    list_display = ("student", "session", "issued_date", "expiry_date")
