from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings


def create_access_token(user) -> str:
    now = datetime.now(timezone.utc)
    exp_minutes = int(getattr(settings, "JWT_EXP_MINUTES", 60) or 60)
    payload = {
        "sub": str(user.pk),
        "username": user.get_username(),
        "role": "admin" if (user.is_staff or user.is_superuser) else "user",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=exp_minutes)).timestamp()),
    }
    secret = getattr(settings, "JWT_SECRET", "")
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    secret = getattr(settings, "JWT_SECRET", "")
    return jwt.decode(token, secret, algorithms=["HS256"])
