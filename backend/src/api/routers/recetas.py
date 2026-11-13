"""Recetas (HU10). Lectura: todos los roles; escritura: Administrador."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import get_current_user, require_roles
from src.core import constants as C
from src.core.database import get_db
from src.models.entities import Receta, Usuario
from src.schemas.schemas import RecetaCreate, RecetaOut, RecetaUpdate
from src.services import auditoria

router = APIRouter(prefix="/recetas", tags=["Recetas"])


@router.get("", response_model=List[RecetaOut])
def listar_recetas(db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    """Lista las recetas ordenadas por espesor (todos los roles)."""
    return db.query(Receta).order_by(Receta.espesor_mm).all()


@router.post("", response_model=RecetaOut, status_code=201)
def crear_receta(payload: RecetaCreate, db: Session = Depends(get_db), admin=Depends(require_roles(C.ROL_ADMIN))):
    """Crea una receta (UC-19, Administrador). Valida los límites (mínimo < máximo) y el nombre único."""
    if payload.limite_min >= payload.limite_max:
        raise HTTPException(status_code=422, detail=C.MSG_LIMITES_INVALIDOS)
    if db.query(Receta).filter(Receta.nombre_receta == payload.nombre_receta).first():
        raise HTTPException(status_code=409, detail="Ya existe una receta con ese nombre")
    receta = Receta(**payload.model_dump())
    db.add(receta)
    db.commit()
    db.refresh(receta)
    auditoria.registrar(db, C.ACC_CREAR, C.ENT_RECETA, admin.id_usuario, receta.id_receta)
    return receta


@router.patch("/{id_receta}", response_model=RecetaOut)
def editar_receta(id_receta: int, payload: RecetaUpdate, db: Session = Depends(get_db),
                  admin=Depends(require_roles(C.ROL_ADMIN))):
    """Edita una receta (UC-19) validando que los límites resultantes sean coherentes."""
    receta = db.get(Receta, id_receta)
    if not receta:
        raise HTTPException(status_code=404, detail=C.MSG_RECETA_NO_ENCONTRADA)
    data = payload.model_dump(exclude_unset=True)
    if data.get("limite_min", receta.limite_min) >= data.get("limite_max", receta.limite_max):
        raise HTTPException(status_code=422, detail=C.MSG_LIMITES_INVALIDOS)
    for campo, valor in data.items():
        setattr(receta, campo, valor)
    db.commit()
    db.refresh(receta)
    auditoria.registrar(db, C.ACC_EDITAR, C.ENT_RECETA, admin.id_usuario, receta.id_receta, str(data))
    return receta
