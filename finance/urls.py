from django.urls import path

from . import views

app_name = "finance"

urlpatterns = [
    path("fees/", views.fee_list_view, name="fee_list"),
    path("fees/create/", views.fee_create_view, name="fee_create"),
    path("fees/<int:fee_id>/", views.fee_detail_view, name="fee_detail"),
    path("categories/", views.fee_categories_view, name="fee_categories"),
]
