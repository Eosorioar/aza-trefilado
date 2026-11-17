"""Reportes: dashboard de KPIs (RF06) y exportación CSV (RF11).
Roles: Supervisor, Gerencia (solo lectura) y Administrador."""
import csv
import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.deps import require_roles, client_ip
from src.core import constants as C
from src.core.database import get_db
from src.models.entities import Inspeccion, Batch, Lote, Receta, Usuario, AlarmaEvento
from src.schemas.schemas import DashboardOut
from src.services import auditoria

router = APIRouter(prefix="/reportes", tags=["Reportes (Supervisor/Gerencia/Administrador)"])
CSV_FORMULA_PREFIX = ("=", "+", "-", "@", "\t", "\r")


def _rango(q, desde, hasta):
    """Aplica el filtro de rango de fechas a una consulta de inspecciones."""
    if desde:
        q = q.filter(Inspeccion.fecha_hora >= desde)
    if hasta:
        q = q.filter(Inspeccion.fecha_hora <= hasta)
    return q


def _validar_rango(desde, hasta) -> None:
    """Rechaza con 422 un rango cuya fecha de inicio es posterior a la de fin."""
    if desde and hasta and desde > hasta:
        raise HTTPException(status_code=422, detail=C.MSG_RANGO_FECHAS)


def _rango_alarmas(q, desde, hasta):
    """Aplica el rango de fechas a una consulta de alarmas, según la fecha de la inspección que la originó
    (misma referencia que el resto de los KPI, aunque la alarma se registre después)."""
    if desde or hasta:
        q = _rango(q.join(Inspeccion, AlarmaEvento.id_inspeccion == Inspeccion.id_inspeccion), desde, hasta)
    return q


def _pct(parte: int, total: int) -> float:
    """Calcula un porcentaje con un decimal; devuelve 0.0 si el total es cero."""
    return round(parte / total * 100, 1) if total else 0.0


def _tendencia(db: Session, desde, hasta) -> list:
    """Calcula el ángulo promedio por día para el gráfico de tendencia (UC-15)."""
    filas = (_rango(db.query(func.date(Inspeccion.fecha_hora).label("fecha"),
                             func.avg(Inspeccion.angulo).label("promedio")), desde, hasta)
             .group_by(func.date(Inspeccion.fecha_hora)).order_by(func.date(Inspeccion.fecha_hora)).all())
    return [{"fecha": str(f.fecha), "angulo_promedio": round(f.promedio, 2)} for f in filas]


def _produccion(db: Session, desde, hasta) -> list:
    """Cuenta las inspecciones por receta para el gráfico de producción."""
    filas = (_rango(db.query(Receta.nombre_receta.label("receta"), func.count(Inspeccion.id_inspeccion).label("total"))
                    .select_from(Inspeccion).join(Batch).join(Lote).join(Receta, Lote.id_receta == Receta.id_receta),
                    desde, hasta).group_by(Receta.nombre_receta).all())
    return [{"receta": f.receta, "total": f.total} for f in filas]


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db),
              _user: Usuario = Depends(require_roles(*C.ROLES_ANALITICA)),
              fecha_desde: Optional[datetime] = Query(default=None),
              fecha_hasta: Optional[datetime] = Query(default=None)):
    """Entrega los KPI del dashboard: totales por estado, tasas, alarmas y series (UC-13 y UC-14).
    Todos los indicadores respetan el rango de fechas; un rango invertido responde 422."""
    _validar_rango(fecha_desde, fecha_hasta)
    base = _rango(db.query(Inspeccion), fecha_desde, fecha_hasta)
    por_estado = dict(_rango(db.query(Inspeccion.estado, func.count(Inspeccion.id_inspeccion)),
                             fecha_desde, fecha_hasta).group_by(Inspeccion.estado).all())
    total = base.count()
    aprobados = por_estado.get(C.ESTADO_APROBADO, 0)
    rechazados = por_estado.get(C.ESTADO_RECHAZADO, 0)
    return DashboardOut(
        total_inspecciones=total, total_aprobados=aprobados, total_rechazados=rechazados,
        total_sin_receta=por_estado.get(C.ESTADO_SIN_RECETA, 0),
        tasa_aprobacion=_pct(aprobados, total), tasa_rechazo=_pct(rechazados, total),
        total_batches=_rango(db.query(func.count(func.distinct(Inspeccion.id_batch))),
                             fecha_desde, fecha_hasta).scalar() or 0,
        total_alarmas=_rango_alarmas(db.query(AlarmaEvento), fecha_desde, fecha_hasta).count(),
        alarmas_pendientes=_rango_alarmas(db.query(AlarmaEvento).filter(AlarmaEvento.reconocida_por.is_(None)),
                                          fecha_desde, fecha_hasta).count(),
        tendencia_angulo=_tendencia(db, fecha_desde, fecha_hasta),
        produccion_por_receta=_produccion(db, fecha_desde, fecha_hasta),
    )


def _celda_segura(valor) -> str:
    """Neutraliza inyección de fórmulas en CSV/Excel (OWASP CSV Injection)."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto.startswith(CSV_FORMULA_PREFIX) else texto


@router.get("/export")
def exportar_csv(request: Request, db: Session = Depends(get_db),
                 user: Usuario = Depends(require_roles(*C.ROLES_ANALITICA)),
                 fecha_desde: Optional[datetime] = Query(default=None),
                 fecha_hasta: Optional[datetime] = Query(default=None),
                 codigo_lote: Optional[str] = Query(default=None, max_length=50)):
    """Exporta las inspecciones filtradas a CSV (UC-16), neutraliza fórmulas y registra la exportación."""
    _validar_rango(fecha_desde, fecha_hasta)
    q = _rango(db.query(Inspeccion).join(Batch).join(Lote), fecha_desde, fecha_hasta)
    if codigo_lote:
        q = q.filter(Lote.codigo_lote == codigo_lote)
    inspecciones = q.order_by(Inspeccion.fecha_hora.desc()).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id_inspeccion", "fecha_hora", "codigo_lote", "numero_batch", "carpeta", "angulo", "estado", "observacion"])
    for i in inspecciones:
        writer.writerow([i.id_inspeccion, i.fecha_hora.isoformat(), i.batch.lote.codigo_lote, i.batch.numero_batch,
                         i.nombre_carpeta, i.angulo, i.estado, _celda_segura(i.observacion)])
    auditoria.registrar(db, C.ACC_EXPORTAR, C.ENT_INSPECCION, user.id_usuario, None,
                        f"Exportó {len(inspecciones)} registros a CSV", client_ip(request))
    return StreamingResponse(iter([buffer.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=inspecciones_export.csv"})
