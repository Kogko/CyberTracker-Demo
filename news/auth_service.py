from django.conf import settings
from django.contrib.auth.models import User
import requests

from .models import UserProfile


def _truthy(value):
    if value is True:
        return True
    if isinstance(value, (int, float)) and value == 1:
        return True
    if isinstance(value, str) and value.strip().lower() in {"true", "1", "yes", "y", "admin"}:
        return True
    return False


def _extract_admin_flag(obj, admin_roles):
    if not isinstance(obj, dict):
        return False
    if _truthy(obj.get("is_admin")) or _truthy(obj.get("isAdmin")):
        return True
    role = obj.get("role") or obj.get("user_role")
    if isinstance(role, str) and role.strip().lower() in admin_roles:
        return True
    roles = obj.get("roles") or obj.get("user_roles")
    if isinstance(roles, list) and any(str(r).strip().lower() in admin_roles for r in roles):
        return True
    permissions = obj.get("permissions")
    if isinstance(permissions, list) and any(str(p).strip().lower() in admin_roles for p in permissions):
        return True
    return False


def authenticate_with_ad_api(username: str, password: str):
    user, _ = authenticate_with_ad_api_result(username, password)
    return user


def authenticate_with_ad_api_result(username: str, password: str):
    if str(getattr(settings, "AD_API_ENABLED", "true")).strip().lower() in {"0", "false", "no"}:
        return None, {"detail": "ad_api_disabled"}
    api_url = getattr(settings, "AD_API_URL", "")
    api_key = getattr(settings, "AD_API_KEY", "")
    user_field = getattr(settings, "AD_API_USERNAME_FIELD", "username")
    pass_field = getattr(settings, "AD_API_PASSWORD_FIELD", "password")
    admin_roles = getattr(settings, "AD_API_ADMIN_ROLES", ["admin"])
    body_mode = getattr(settings, "AD_API_BODY_MODE", "json")
    auth_header = getattr(settings, "AD_API_AUTH_HEADER", "Authorization")
    token_prefix = getattr(settings, "AD_API_TOKEN_PREFIX", "Bearer")
    extra_headers_raw = getattr(settings, "AD_API_EXTRA_HEADERS", "")
    if not api_url or not api_key:
        return None, {"detail": "missing_ad_api"}

    headers = {
        auth_header: f"{token_prefix} {api_key}".strip(),
        "X-API-Key": api_key,
    }
    if extra_headers_raw:
        for pair in extra_headers_raw.split(";"):
            if "=" not in pair:
                continue
            key, value = pair.split("=", 1)
            key = key.strip()
            value = value.strip()
            if key:
                headers[key] = value
    payload = {user_field: username, pass_field: password}

    try:
        if body_mode == "form":
            response = requests.post(api_url, data=payload, headers=headers, timeout=10)
        else:
            response = requests.post(api_url, json=payload, headers=headers, timeout=10)
    except requests.RequestException:
        return None, {"detail": "ad_api_unreachable"}

    if response.status_code < 200 or response.status_code >= 300:
        return None, {"detail": "ad_api_status", "status": response.status_code}

    try:
        data = response.json()
    except ValueError:
        return None, {"detail": "ad_api_invalid_json"}

    candidates = [data]
    if isinstance(data, dict):
        candidates.extend([data.get("data"), data.get("user")])
    is_admin = any(_extract_admin_flag(item, admin_roles) for item in candidates)
    if not is_admin:
        return None, {"detail": "forbidden"}

    email = data.get("email") or data.get("mail") or ""
    first_name = data.get("first_name") or data.get("given_name") or username
    last_name = data.get("last_name") or data.get("surname") or ""
    department = data.get("department") or data.get("dept") or ""

    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
            "is_staff": True,
            "is_superuser": True,
        },
    )

    if created:
        user.set_unusable_password()
        user.save()
    else:
        changed = False
        if email and user.email != email:
            user.email = email
            changed = True
        if first_name and user.first_name != first_name:
            user.first_name = first_name
            changed = True
        if last_name and user.last_name != last_name:
            user.last_name = last_name
            changed = True
        if not user.is_staff:
            user.is_staff = True
            changed = True
        if not user.is_superuser:
            user.is_superuser = True
            changed = True
        if changed:
            user.save()

    profile, _ = UserProfile.objects.get_or_create(user=user)
    if department and profile.department != department:
        profile.department = department
        profile.save()

    return user, {"detail": "ok"}


def authenticate_local_admin(username: str, password: str):
    local_username = getattr(settings, "LOCAL_ADMIN_USERNAME", "")
    local_password = getattr(settings, "LOCAL_ADMIN_PASSWORD", "")
    if not local_username or not local_password:
        return None
    if username != local_username or password != local_password:
        return None

    user, created = User.objects.get_or_create(
        username=local_username,
        defaults={"is_staff": True, "is_superuser": True},
    )
    if created:
        user.set_password(local_password)
        user.save()
        return user

    changed = False
    if not user.is_staff:
        user.is_staff = True
        changed = True
    if not user.is_superuser:
        user.is_superuser = True
        changed = True
    if not user.check_password(local_password):
        user.set_password(local_password)
        changed = True
    if changed:
        user.save()
    return user
