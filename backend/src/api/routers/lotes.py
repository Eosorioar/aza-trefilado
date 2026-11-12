"""Lotes (día de producción), batches y trazabilidad (HU08, HU11)."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import get_current_user, require_roles
from src.core import constants as C
from src.core.database import get_db
from src.models.entities import Lote, Receta, Batch, Inspeccion, Usuario
from src.schemas.schemas import LoteOut, LoteRecetaUpdate, BatchOut
from src.services import auditoria

router = APIRouter(prefix="/lotes", tags=["Lotes y trazabilidad"])


def _lote_o_404(db: Session, id_lote: int) -> Lote:
    """Busca un lote por id o responde 404."""
    lote = db.get(Lote, id_lote)
    if not lote:
        raise HTTPException(status_code=404, detail=C.MSG_LOTE_NO_ENCONTRADO)
    return lote


@router.get("", response_model=List[LoteOut])
def listar_lotes(db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    """Lista los lotes, del día de producción más reciente al más antiguo."""
    return db.query(Lote).order_by(Lote.fecha_produccion.desc()).all()


@router.put("/{id_lote}/receta", response_model=LoteOut)
def asignar_receta(id_lote: int, payload: LoteRecetaUpdate, db: Session = Depends(get_db),
                   user=Depends(require_roles(C.ROL_SUPERVISOR, C.ROL_ADMIN))):
    """Una línea = una receta por día (el cambio implica mover la maquinaria)."""
    lote = _lote_o_404(db, id_lote)
    if not db.get(Receta, payload.id_receta):
        raise HTTPException(status_code=422, detail=C.MSG_RECETA_NO_ENCONTRADA)
    lote.id_receta = payload.id_receta
    db.commit()
    db.refresh(lote)
    auditoria.registrar(db, C.ACC_EDITAR, C.ENT_LOTE, user.id_usuario, lote.id_lote,
                        f"Receta del lote -> {payload.id_receta}")
    return lote


@router.delete("/{id_lote}", status_code=204)
def eliminar_lote(id_lote: int, db: Session = Depends(get_db), admin=Depends(require_roles(C.ROL_ADMIN))):
    """No se puede eliminar un lote con inspecciones asociadas (trazabilidad)."""
    lote = _lote_o_404(db, id_lote)
    con_datos = db.query(Inspeccion).join(Batch).filter(Batch.id_lote == id_lote).first() is not None
    if con_datos:
        raise HTTPException(status_code=409, detail="No se puede eliminar un lote con inspecciones asociadas.")
    db.delete(lote)
    db.commit()
    auditoria.registrar(db, "eliminar", C.ENT_LOTE, admin.id_usuario, id_lote)


@router.get("/{id_lote}/batches", response_model=List[BatchOut])
def listar_batches(id_lote: int, db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    """Lista los batches de un lote en orden de corrida."""
    _lote_o_404(db, id_lote)
    return db.query(Batch).filter(Batch.id_lote == id_lote).order_by(Batch.numero_batch).all()


def _resumen_batch(batch: Batch, inspecciones: list) -> dict:
    """Resume un batch: totales, aprobadas, rechazadas y la lista de sus inspecciones."""
    aprobadas = sum(1 for i in inspecciones if i.estado == C.ESTADO_APROBADO)
    return {
        "id_batch": batch.id_batch, "numero_batch": batch.numero_batch,
        "fecha_inicio": batch.fecha_inicio, "fecha_fin": batch.fecha_fin,
        "total": len(inspecciones), "aprobadas": aprobadas,
        "rechazadas": sum(1 for i in inspecciones if i.estado == C.ESTADO_RECHAZADO),
        "inspecciones": [
            {"id_inspeccion": i.id_inspeccion, "nombre_carpeta": i.nombre_carpeta,
             "angulo": i.angulo, "estado": i.estado, "fecha_hora": i.fecha_hora}
            for i in inspecciones
        ],
    }


@router.get("/{id_lote}/trazabilidad")
def trazabilidad_lote(id_lote: int, db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    """HU08: Lote → Batches → Inspecciones en orden cronológico."""
    lote = _lote_o_404(db, id_lote)
    batches = db.query(Batch).filter(Batch.id_lote == id_lote).order_by(Batch.numero_batch).all()
    resumenes = []
    for b in batches:
        insp = (db.query(Inspeccion).filter(Inspeccion.id_batch == b.id_batch)
                .order_by(Inspeccion.fecha_hora, Inspeccion.id_inspeccion).all())
        resumenes.append(_resumen_batch(b, insp))
    total = sum(r["total"] for r in resumenes)
    aprobadas = sum(r["aprobadas"] for r in resumenes)
    return {
        "id_lote": lote.id_lote, "codigo_lote": lote.codigo_lote,
        "fecha_produccion": lote.fecha_produccion, "estado_lote": lote.estado_lote,
        "receta": lote.receta.nombre_receta if lote.receta else None,
        "total_batches": len(batches), "total_inspecciones": total,
        "total_aprobadas": aprobadas, "total_rechazadas": sum(r["rechazadas"] for r in resumenes),
        "porcentaje_aprobacion": round(aprobadas / total * 100, 1) if total else None,
        "batches": resumenes,
    }
