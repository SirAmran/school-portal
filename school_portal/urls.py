"""
URL configuration for school_portal project.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("students/", include("students.urls")),
    path("teachers/", include("teachers.urls")),
    path("results/", include("results.urls")),
    path("finance/", include("finance.urls")),
    path("parents/", include("parents.urls")),
    path("reports/", include("reports.urls")),
    path("notifications/", include("notifications.urls")),
    path("", RedirectView.as_view(pattern_name="accounts:login", permanent=False)),
    # Additional app routes (teachers/, results/, fees/, parents/)
    # are added phase by phase as each module is built.
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
