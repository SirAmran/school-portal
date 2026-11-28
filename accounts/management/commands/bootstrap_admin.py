import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Create the initial Super Admin from environment variables. Safe to run "
        "on every deploy: an existing account's password is never overwritten."
    )

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")

        if not username or not password:
            self.stdout.write(
                "DJANGO_SUPERUSER_USERNAME/PASSWORD not set - skipping admin bootstrap."
            )
            return

        User = get_user_model()
        user = User.objects.filter(username=username).first()

        if user is not None:
            # Never reset the password of an existing account: the owner may
            # have changed it since the first deploy.
            changed_fields = []
            if not user.is_staff:
                user.is_staff = True
                changed_fields.append("is_staff")
            if not user.is_superuser:
                user.is_superuser = True
                changed_fields.append("is_superuser")
            if user.role != User.Role.SUPER_ADMIN:
                user.role = User.Role.SUPER_ADMIN
                changed_fields.append("role")
            if not user.has_usable_password():
                user.set_password(password)
                changed_fields.append("password")
            if changed_fields:
                user.save(update_fields=changed_fields)
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Updated existing account '{username}' for admin access."
                    )
                )
            else:
                self.stdout.write(
                    f"Super Admin '{username}' already exists - leaving it unchanged."
                )
            return

        User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
            role=User.Role.SUPER_ADMIN,
            must_change_password=True,
        )
        self.stdout.write(self.style.SUCCESS(f"Created Super Admin '{username}'."))
