from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User

from .auth_service import authenticate_local_admin, authenticate_with_ad_api


class ActiveDirectoryBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        user = authenticate_local_admin(username, password)
        if user:
            return user
        return authenticate_with_ad_api(username, password)

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
