from django.urls import path

from . import views

app_name = "students"

urlpatterns = [
    path("profile/", views.profile_view, name="profile"),
    path("id-card/", views.id_card_view, name="id_card"),
    path("id-card/download/", views.id_card_pdf_view, name="id_card_pdf"),
    path("academic-history/", views.academic_history_view, name="academic_history"),
    path("fees/", views.my_fees_view, name="my_fees"),
]
