from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("password/forgot/", views.forgot_password_view, name="forgot_password"),
    path("password/reset/<uuid:token>/", views.reset_password_view, name="reset_password"),
    path("password/change/", views.change_password_view, name="change_password"),
    path("profile/", views.profile_view, name="profile"),

    path("dashboard/", views.dashboard_redirect_view, name="dashboard_redirect"),
    path("dashboard/super-admin/", views.dashboard_super_admin, name="dashboard_super_admin"),
    path("dashboard/teacher/", views.dashboard_teacher, name="dashboard_teacher"),
    path("dashboard/student/", views.dashboard_student, name="dashboard_student"),
    path("dashboard/parent/", views.dashboard_parent, name="dashboard_parent"),
]
