from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Parent, PasswordResetToken, Student, Teacher, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "is_active_account")
    list_filter = ("role", "is_active_account")
    fieldsets = UserAdmin.fieldsets + (
        ("School Portal", {"fields": ("role", "phone_number", "profile_photo", "is_active_account", "must_change_password")}),
    )


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("staff_id", "user", "qualification", "is_active")
    search_fields = ("staff_id", "user__first_name", "user__last_name")


@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ("user", "occupation")
    search_fields = ("user__first_name", "user__last_name")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("admission_number", "user", "current_class", "current_session", "status")
    list_filter = ("current_class", "status")
    search_fields = ("admission_number", "user__first_name", "user__last_name")


admin.site.register(PasswordResetToken)
