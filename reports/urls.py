from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("report-card/<int:student_id>/<int:term_id>/", views.report_card_pdf_view, name="report_card"),
    path("transcript/<int:student_id>/", views.transcript_pdf_view, name="transcript"),
    path("class-report-cards/<int:class_id>/<int:term_id>/", views.class_report_cards_zip_view, name="class_report_cards"),
]
