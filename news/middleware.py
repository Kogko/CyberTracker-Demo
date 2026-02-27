from django.contrib.auth import login
from django.contrib.auth.models import User
from django.utils.deprecation import MiddlewareMixin
from jwt import ExpiredSignatureError, InvalidTokenError

from .jwt_utils import decode_access_token


class JWTAuthenticationMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if hasattr(request, "user") and request.user.is_authenticated:
            return None

        token = ""
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.replace("Bearer ", "", 1).strip()
        if not token:
            token = request.COOKIES.get("access_token", "")
        if not token:
            return None

        try:
            payload = decode_access_token(token)
        except (ExpiredSignatureError, InvalidTokenError, KeyError):
            return None

        user_id = payload.get("sub")
        if not user_id:
            return None

        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

        request.user = user
        request._cached_user = user
        # Also create a Django session so @login_required works
        # even after JWT expires or server restarts
        if not request.session.get("_auth_user_id"):
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return None
