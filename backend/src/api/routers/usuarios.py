"""Gestión de usuarios — solo Administrador (HU09)."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import require_roles
from src.core import constants as C
from src.core.database import get_db
from src.core.password_policy import validar_password
from src.core.security import hash_password
from src.models.entities import Usuario, Rol
from src.schemas.schemas import UsuarioCreate, UsuarioOut, UsuarioUpdate
from src.services import auditoria

router = APIRouter(prefix="/usuarios", tags=["Usuarios (Administrador)"])


def _rol_o_422(db: Session, nombre: str) -> Rol:
    """Busca un rol por nombre o responde 422 si no existe."""
    rol = db.query(Rol).filter(Rol.nombre_rol == nombre).first()
    if not rol:
        raise HTTPException(status_code=422, detail=f"Rol '{nombre}' no existe")
    return rol


def _exigir_password_valida(password: str, username: str) -> None:
    """Aplica la política de contraseñas y responde 422 con los incumplimientos."""
    errores = validar_password(password, username)
    if errores:
        raise HTTPException(status_code=422, detail=" ".join(errores))


@router.get("", response_model=List[UsuarioOut])
def listar_usuarios(db: Session = Depends(get_db), _admin=Depends(require_roles(C.ROL_ADMIN))):
    """Lista todos los usuarios (UC-17, solo Administrador)."""
    return [UsuarioOut.from_orm_custom(u) for u in db.query(Usuario).order_by(Usuario.id_usuario).all()]


@router.post("", response_model=UsuarioOut, status_code=201)
def crear_usuario(payload: UsuarioCreate, db: Session = Depends(get_db), admin=Depends(require_roles(C.ROL_ADMIN))):
    """Crea un usuario con su rol y contraseña inicial válida (UC-17); audita la acción."""
    if db.query(Usuario).filter(Usuario.username == payload.username).first():
        raise HTTPException(status_code=409, detail="El nombre de usuario ya existe")
    rol = _rol_o_422(db, payload.rol)
    _exigir_password_valida(payload.password, payload.username)
    nuevo = Usuario(username=payload.username, password_hash=hash_password(payload.password),
                    id_rol=rol.id_rol, activo=True)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    auditoria.registrar(db, C.ACC_CREAR, C.ENT_USUARIO, admin.id_usuario, nuevo.id_usuario,
                        f"Creó usuario '{nuevo.username}' con rol {rol.nombre_rol}")
    return UsuarioOut.from_orm_custom(nuevo)


def _exigir_otro_admin_activo(db: Session, usuario: Usuario, payload: UsuarioUpdate) -> None:
    """Impide dejar el sistema sin administradores: no se puede desactivar ni quitar el rol al último
    administrador activo (responde 409)."""
    es_admin_activo = usuario.activo and usuario.rol.nombre_rol == C.ROL_ADMIN
    deja_de_serlo = payload.activo is False or (payload.rol is not None and payload.rol != C.ROL_ADMIN)
    if not (es_admin_activo and deja_de_serlo):
        return
    otros = (db.query(Usuario).join(Rol).filter(Usuario.activo.is_(True), Rol.nombre_rol == C.ROL_ADMIN,
                                               Usuario.id_usuario != usuario.id_usuario).count())
    if otros == 0:
        raise HTTPException(status_code=409, detail=C.MSG_ULTIMO_ADMIN)


def _aplicar_cambios(db: Session, usuario: Usuario, payload: UsuarioUpdate) -> list:
    """Aplica activación, cambio de rol y restablecimiento de clave (UC-18).
    Un cambio de rol o de clave incrementa ``token_version`` para cerrar sus sesiones."""
    cambios = []
    if payload.activo is not None:
        usuario.activo = payload.activo
        cambios.append(f"activo={payload.activo}")
    if payload.rol is not None:
        usuario.id_rol = _rol_o_422(db, payload.rol).id_rol
        usuario.token_version += 1
        cambios.append(f"rol={payload.rol}")
    if payload.password is not None:
        _exigir_password_valida(payload.password, usuario.username)
        usuario.password_hash = hash_password(payload.password)
        usuario.token_version += 1
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = None
        cambios.append("password restablecida")
    return cambios


@router.patch("/{id_usuario}", response_model=UsuarioOut)
def actualizar_usuario(id_usuario: int, payload: UsuarioUpdate, db: Session = Depends(get_db),
                       admin=Depends(require_roles(C.ROL_ADMIN))):
    """Actualiza un usuario (UC-17 y UC-18) y deja el detalle de los cambios en la auditoría."""
    usuario = db.get(Usuario, id_usuario)
    if not usuario:
        raise HTTPException(status_code=404, detail=C.MSG_USUARIO_NO_ENCONTRADO)
    _exigir_otro_admin_activo(db, usuario, payload)
    cambios = _aplicar_cambios(db, usuario, payload)
    db.commit()
    db.refresh(usuario)
    auditoria.registrar(db, C.ACC_EDITAR, C.ENT_USUARIO, admin.id_usuario, usuario.id_usuario,
                        "; ".join(cambios) or "sin cambios")
    return UsuarioOut.from_orm_custom(usuario)
