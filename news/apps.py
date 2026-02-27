import os

from django.apps import AppConfig
from django.db.models.signals import post_migrate


class NewsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'news'

    def ready(self):
        def ensure_local_admin(sender, **kwargs):
            from django.contrib.auth.models import User

            username = os.getenv("LOCAL_ADMIN_USERNAME", "").strip()
            password = os.getenv("LOCAL_ADMIN_PASSWORD", "")
            if not username or not password:
                return

            user, created = User.objects.get_or_create(
                username=username,
                defaults={"is_staff": True, "is_superuser": True},
            )
            if created:
                user.set_password(password)
                user.save()
                return

            changed = False
            if not user.is_staff:
                user.is_staff = True
                changed = True
            if not user.is_superuser:
                user.is_superuser = True
                changed = True
            if not user.check_password(password):
                user.set_password(password)
                changed = True
            if changed:
                user.save()

        post_migrate.connect(ensure_local_admin, sender=self)
