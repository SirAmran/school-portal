from django.urls import path

from . import views

app_name = "results"

urlpatterns = [
    path("entry/<int:assignment_id>/", views.entry_view, name="entry"),
    path("approve/<int:assignment_id>/<int:term_id>/", views.approve_results, name="approve"),
]
