from django.urls import path

from . import views

app_name = "teachers"

urlpatterns = [
    path("classes/", views.my_classes_view, name="my_classes"),
    path("classes/<int:class_id>/roster/", views.class_roster_view, name="class_roster"),

    path("notes/", views.notes_list_view, name="notes_list"),
    path("notes/upload/", views.notes_upload_view, name="notes_upload"),
    path("notes/<int:note_id>/delete/", views.notes_delete_view, name="notes_delete"),

    path("assignments/", views.assignments_list_view, name="assignments_list"),
    path("assignments/create/", views.assignments_create_view, name="assignments_create"),
    path("assignments/<int:assignment_id>/submissions/", views.assignment_submissions_view, name="assignment_submissions"),
    path("submissions/<int:submission_id>/grade/", views.submission_grade_view, name="submission_grade"),

    path("announcements/", views.announcements_list_view, name="announcements_list"),
    path("announcements/create/", views.announcements_create_view, name="announcements_create"),

    path("reports/<int:assignment_id>/", views.subject_report_view, name="subject_report"),
]
