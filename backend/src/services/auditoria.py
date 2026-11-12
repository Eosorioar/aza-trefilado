"""Registro de eventos de auditoría (trazabilidad de acciones, HU13)."""
from typing import Optional

from sqlalchemy.orm import Session

from src.models.entities import LogAuditoria


def registrar(db: Session, accion: str, entidad: str, id_usuario: Optional[int] = None,
              id_entidad: Optional[int] = None, detalle: Optional[str] = None,
              ip: Optional[str] = None, commit: bool = True) -> None:
    """Guarda un evento de auditoría con usuario, acción, entidad, detalle e IP."""
    db.add(LogAuditoria(id_usuario=id_usuario, accion=accion, entidad_afectada=entidad,
                        id_entidad_afectada=id_entidad, detalle=detalle, ip_origen=ip))
    if commit:
        db.commit()
