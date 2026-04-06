from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import HTTPException, status
from jose import jwt

from app.config import settings
from app.database import get_client


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(user_id: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": user_id, "role": role, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def register(email: str, full_name: str, password: str) -> tuple[dict, str]:
    """Create a new user with the default 'viewer' role and return the user + JWT."""
    db = get_client()

    existing = db.table("users").select("id").eq("email", email).execute()
    if existing.data:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    new_user = {
        "email": email,
        "full_name": full_name,
        "hashed_password": hash_password(password),
        "role": "viewer",
        "is_active": True,
    }
    result = db.table("users").insert(new_user).execute()
    user = result.data[0]
    token = create_access_token(user_id=user["id"], role=user["role"])
    return user, token


def login(email: str, password: str) -> str:
    db = get_client()
    result = db.table("users").select("*").eq("email", email).execute()

    if not result.data:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    user = result.data[0]

    if not user["is_active"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

    if not verify_password(password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    return create_access_token(user_id=user["id"], role=user["role"])
