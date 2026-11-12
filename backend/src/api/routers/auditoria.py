"""Log de auditoría — solo lectura, solo Administrador (HU13)."""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.deps import require_roles
from src.core.constants import ROL_ADMIN
from src.core.database import get_db
from src.models.entities import LogAuditoria
from src.schemas.schemas import LogAuditoriaOut

router = APIRouter(prefix="/auditoria", tags=["Auditoría (Administrador)"])


@router.get("", response_model=List[LogAuditoriaOut])
def listar_log(db: Session = Depends(get_db), _admin=Depends(require_roles(ROL_ADMIN)),
               id_usuario: Optional[int] = Query(default=None),
               accion: Optional[str] = Query(default=None, max_length=50),
               fecha_desde: Optional[datetime] = Query(default=None),
               fecha_hasta: Optional[datetime] = Query(default=None),
               limit: int = Query(default=200, ge=1, le=1000)):
    """Lista los eventos de auditoría con filtros por usuario, acción y fechas (UC-21).
    Solo Administrador; el límite máximo es de 1000 registros."""
    q = db.query(LogAuditoria)
    if id_usuario:
        q = q.filter(LogAuditoria.id_usuario == id_usuario)
    if accion:
        q = q.filter(LogAuditoria.accion == accion)
    if fecha_desde:
        q = q.filter(LogAuditoria.fecha_hora >= fecha_desde)
    if fecha_hasta:
        q = q.filter(LogAuditoria.fecha_hora <= fecha_hasta)
    return q.order_by(LogAuditoria.fecha_hora.desc(), LogAuditoria.id_log.desc()).limit(limit).all()
