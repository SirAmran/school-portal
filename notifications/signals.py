from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import User
from announcements.models import Announcement
from assignments.models import Assignment

from .utils import notify_many


@receiver(post_save, sender=Announcement)
def notify_announcement_audience(sender, instance, created, **kwargs):
    if not created:
        return

    audience_to_roles = {
        Announcement.Audience.ALL: [User.Role.STUDENT, User.Role.PARENT, User.Role.TEACHER],
        Announcement.Audience.STUDENTS: [User.Role.STUDENT],
        Announcement.Audience.PARENTS: [User.Role.PARENT],
        Announcement.Audience.TEACHERS: [User.Role.TEACHER],
    }
    roles = audience_to_roles.get(instance.audience, [])
    recipients = User.objects.filter(role__in=roles)
    notify_many(
        recipients,
        title=f"New announcement: {instance.title}",
        message=instance.body[:200],
    )


@receiver(post_save, sender=Assignment)
def notify_class_of_new_assignment(sender, instance, created, **kwargs):
    if not created:
        return

    from accounts.models import Student

    students = Student.objects.filter(current_class=instance.school_class).select_related("user")
    notify_many(
        [s.user for s in students],
        title=f"New assignment: {instance.title}",
        message=f"{instance.subject.name} - due {instance.deadline:%b %d, %Y %H:%M}",
    )
