"""Autenticación (HU01): bloqueo por intentos fallidos, mensajes genéricos,
rate limiting, auditoría de accesos y cambio de contraseña con política NIST."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from src.api.deps import get_current_user, client_ip
from src.core import constants as C
from src.core.config import settings
from src.core.database import get_db
from src.core.password_policy import validar_password
from src.core.ratelimit import login_rate_limit
from src.core.security import verify_password, hash_password, hash_ficticio, create_access_token
from src.core.timeutil import ahora_local
from src.models.entities import Usuario
from src.schemas.schemas import Token, UsuarioOut, CambioPassword
from src.services import auditoria

router = APIRouter(prefix="/auth", tags=["Autenticación"])


def _registrar_fallo(db: Session, user: Usuario, ip: str) -> None:
    """Cuenta un intento fallido de ingreso y bloquea la cuenta al alcanzar el máximo (política P3)."""
    user.intentos_fallidos = (user.intentos_fallidos or 0) + 1
    auditoria.registrar(db, C.ACC_LOGIN_FALLIDO, C.ENT_USUARIO, user.id_usuario, user.id_usuario,
                        f"Intento fallido {user.intentos_fallidos}", ip, commit=False)
    if user.intentos_fallidos >= settings.max_login_attempts:
        user.bloqueado_hasta = ahora_local() + timedelta(minutes=settings.lockout_minutes)
        user.intentos_fallidos = 0
        auditoria.registrar(db, C.ACC_BLOQUEO, C.ENT_USUARIO, user.id_usuario, user.id_usuario,
                            f"Bloqueo por {settings.lockout_minutes} min", ip, commit=False)
    db.commit()


@router.post("/login", response_model=Token, dependencies=[Depends(login_rate_limit)])
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Inicia sesión (UC-01): valida bloqueo, credenciales y estado activo, y emite un JWT.
    El mensaje de error es genérico para no revelar si el usuario existe (P5)."""
    ip = client_ip(request)
    user = db.query(Usuario).filter(Usuario.username == form.username).first()

    if user and user.bloqueado_hasta and user.bloqueado_hasta > ahora_local():
        raise HTTPException(status_code=status.HTTP_423_LOCKED,
                            detail="Cuenta bloqueada temporalmente. Intente más tarde.")

    # Se verifica siempre contra un hash (el real o uno ficticio) para que la respuesta tarde lo mismo
    # exista o no el usuario y esté activo o no (P5: sin enumeración de usuarios por tiempo).
    clave_correcta = verify_password(form.password, user.password_hash if user else hash_ficticio())
    if not user or not user.activo or not clave_correcta:
        if user:
            _registrar_fallo(db, user, ip)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=C.MSG_CREDENCIALES)

    user.intentos_fallidos = 0
    user.bloqueado_hasta = None
    auditoria.registrar(db, C.ACC_LOGIN_OK, C.ENT_USUARIO, user.id_usuario, user.id_usuario, None, ip)
    token = create_access_token(user.username, user.rol.nombre_rol, user.token_version)
    return Token(access_token=token, rol=user.rol.nombre_rol, username=user.username)


@router.get("/me", response_model=UsuarioOut)
def me(current_user: Usuario = Depends(get_current_user)):
    """Devuelve los datos del usuario autenticado."""
    return UsuarioOut.from_orm_custom(current_user)


@router.post("/cambiar-password", status_code=204)
def cambiar_password(payload: CambioPassword, request: Request, db: Session = Depends(get_db),
                     user: Usuario = Depends(get_current_user)):
    """Cambia la contraseña propia (UC-03) aplicando la política NIST e invalida los tokens anteriores."""
    if not verify_password(payload.password_actual, user.password_hash):
        raise HTTPException(status_code=400, detail="La contraseña actual no es correcta")
    errores = validar_password(payload.password_nueva, user.username)
    if errores:
        raise HTTPException(status_code=422, detail=" ".join(errores))
    user.password_hash = hash_password(payload.password_nueva)
    user.token_version += 1  # invalida los tokens emitidos anteriormente
    auditoria.registrar(db, C.ACC_CAMBIO_PASSWORD, C.ENT_USUARIO, user.id_usuario, user.id_usuario,
                        None, client_ip(request))
