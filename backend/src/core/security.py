"""Hashing de contraseñas (bcrypt con sal) y tokens JWT (PyJWT)."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt

from src.core.config import settings

ISSUER = "aza-trefilado"


def hash_password(password: str) -> str:
    """Genera el hash bcrypt con sal aleatoria de una contraseña (política P2)."""
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


_HASH_FICTICIO: Optional[str] = None


def hash_ficticio() -> str:
    """Hash bcrypt de una clave descartable, con el mismo costo que los hashes reales.
    Se usa para gastar el mismo tiempo cuando el usuario no existe (política P5)."""
    global _HASH_FICTICIO
    if _HASH_FICTICIO is None:
        _HASH_FICTICIO = hash_password(uuid.uuid4().hex)
    return _HASH_FICTICIO


def verify_password(password: str, password_hash: str) -> bool:
    """Compara una contraseña con su hash; devuelve False si el hash es inválido."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, rol: str, token_version: int = 0) -> str:
    """Emite un JWT firmado con emisor, jti, versión de token y expiración (política P6)."""
    ahora = datetime.now(timezone.utc)
    payload = {
        "sub": subject, "rol": rol, "tv": token_version, "iss": ISSUER,
        "jti": uuid.uuid4().hex, "iat": ahora,
        "exp": ahora + timedelta(minutes=settings.token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> Optional[dict]:
    """Decodifica y valida un JWT; devuelve None si es inválido, expiró o fue manipulado."""
    try:
        return jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm], issuer=ISSUER,
            options={"require": ["exp", "iss", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
