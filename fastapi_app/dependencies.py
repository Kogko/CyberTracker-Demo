import os
import hashlib
import base64
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import models, database

# Secret key for JWT. In prod, read from env.
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "cyber-tracker-fastapi-secret-key-123456")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login/")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a Django PBKDF2-SHA256 password hash using Python's built-in hashlib.
    Django format: pbkdf2_sha256$<iterations>$<salt>$<hash_b64>
    """
    if not hashed_password.startswith('pbkdf2_sha256$'):
        return False
    
    try:
        parts = hashed_password.split('$')
        if len(parts) != 4:
            return False
        
        _, iterations_str, salt, stored_hash_b64 = parts
        iterations = int(iterations_str)
        
        # Compute the hash using the same parameters
        dk = hashlib.pbkdf2_hmac(
            'sha256',
            plain_password.encode('utf-8'),
            salt.encode('utf-8'),
            iterations
        )
        computed_hash_b64 = base64.b64encode(dk).decode('ascii')
        
        # Constant-time comparison
        import hmac
        return hmac.compare_digest(computed_hash_b64, stored_hash_b64)
    except Exception:
        return False

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise credentials_exception
    return user
