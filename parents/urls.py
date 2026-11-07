from django.urls import path

from . import views

app_name = "parents"

urlpatterns = [
    path("children/", views.children_list_view, name="children_list"),
    path("children/<int:child_id>/", views.child_detail_view, name="child_detail"),
]
