"""Hashing de contraseñas (bcrypt con sal) y tokens JWT (python-jose)."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from jose import jwt, JWTError

from src.core.config import settings

ISSUER = "aza-trefilado"


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, rol: str, token_version: int = 0) -> str:
    ahora = datetime.now(timezone.utc)
    payload = {
        "sub": subject, "rol": rol, "tv": token_version, "iss": ISSUER,
        "jti": uuid.uuid4().hex, "iat": ahora,
        "exp": ahora + timedelta(minutes=settings.token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm], issuer=ISSUER)
    except JWTError:
        return None
