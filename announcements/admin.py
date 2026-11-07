from django.contrib import admin

from .models import Announcement


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "audience", "posted_by", "posted_at", "expiry_date")
    list_filter = ("audience",)
