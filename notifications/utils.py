from .models import Notification


def notify(user, title, message, link=""):
    if user is None:
        return
    Notification.objects.create(recipient=user, title=title, message=message, link=link)


def notify_many(users, title, message, link=""):
    Notification.objects.bulk_create([
        Notification(recipient=user, title=title, message=message, link=link)
        for user in users
    ])
