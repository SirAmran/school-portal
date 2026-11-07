from django.contrib import admin

from .models import AcademicSession, Attendance, SchoolClass, Subject, SubjectAssignment, Term, Timetable


@admin.register(AcademicSession)
class AcademicSessionAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_current")


@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ("name", "session", "start_date", "end_date", "is_current")
    list_filter = ("session",)


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ("name", "level", "class_teacher", "capacity")
    list_filter = ("level",)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name", "code")


@admin.register(SubjectAssignment)
class SubjectAssignmentAdmin(admin.ModelAdmin):
    list_display = ("teacher", "subject", "school_class", "session")
    list_filter = ("session", "school_class")


@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ("school_class", "subject", "teacher", "day", "start_time", "end_time")
    list_filter = ("day", "school_class")


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("student", "school_class", "date", "status", "term")
    list_filter = ("status", "school_class", "term")
    search_fields = ("student__admission_number",)
