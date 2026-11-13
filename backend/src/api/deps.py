"""Dependencias de la API: usuario autenticado, RBAC en servidor (RNF02) y
API key del Sistema de Captura (comparación en tiempo constante)."""
import hmac
from typing import Optional

from fastapi import Depends, HTTPException, status, Header, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.database import get_db
from src.core.security import decode_access_token
from src.models.entities import Usuario

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Usuario:
    """Devuelve el usuario del token JWT; responde 401 si el token es inválido, expiró,
    el usuario está inactivo o su versión de token (``tv``) ya no coincide."""
    error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                          detail="Credenciales inválidas o expiradas",
                          headers={"WWW-Authenticate": "Bearer"})
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        raise error
    user = db.query(Usuario).filter(Usuario.username == payload["sub"]).first()
    if user is None or not user.activo or payload.get("tv") != user.token_version:
        raise error
    return user


def require_roles(*roles_permitidos: str):
    """Exige uno de los roles indicados; responde 403 si no corresponde."""
    def checker(current_user: Usuario = Depends(get_current_user)) -> Usuario:
        """Deja pasar solo si el rol del usuario autenticado está entre los permitidos (403 si no)."""
        if current_user.rol.nombre_rol not in roles_permitidos:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="Su rol no tiene permiso para esta acción.")
        return current_user
    return checker


def verify_capture_api_key(x_api_key: Optional[str] = Header(default=None)) -> bool:
    """Valida la API key del Sistema de Captura con comparación en tiempo constante."""
    if not x_api_key or not hmac.compare_digest(x_api_key.encode(), settings.capture_api_key.encode()):
        raise HTTPException(status_code=401, detail="API key de captura inválida")
    return True


def client_ip(request: Request) -> str:
    """Devuelve la IP del cliente para registrarla en la auditoría."""
    return request.client.host if request.client else "desconocida"
