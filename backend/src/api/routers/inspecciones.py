"""
Inspecciones: ingesta desde el Sistema de Captura (API key), consulta con
filtros y vistas por rol, detalle con metricas.json crudo y evidencia.
"""
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from src.api.deps import get_current_user, verify_capture_api_key
from src.core import constants as C
from src.core.config import settings
from src.core.database import get_db
from src.core.timeutil import ahora_local
from src.models.entities import Inspeccion, Batch, Lote, Receta, Usuario
from src.schemas.schemas import (
    InspeccionCreate, InspeccionCreateResponse, InspeccionOut, InspeccionDetalle,
)
from src.services.ingesta import ingestar

router = APIRouter(prefix="/inspecciones", tags=["Inspecciones"])
ARCHIVO_RESULTADO = "resultado_analisis.png"


@router.post("", response_model=InspeccionCreateResponse, status_code=201)
def registrar_inspeccion(payload: InspeccionCreate, db: Session = Depends(get_db),
                         _auth=Depends(verify_capture_api_key)):
    """Idempotente: reenviar la misma carpeta devuelve la inspección existente."""
    r = ingestar(db, payload)
    return InspeccionCreateResponse(
        id_inspeccion=r.inspeccion.id_inspeccion, estado=r.inspeccion.estado, creada=r.creada,
        alarma_generada=r.alarma is not None, id_alarma=r.alarma.id_alarma if r.alarma else None,
        codigo_lote=r.lote.codigo_lote, numero_batch=r.batch.numero_batch,
    )


def _nombre_receta(insp: Inspeccion) -> Optional[str]:
    """Devuelve el nombre de la receta del lote de la inspección, o None si no tiene."""
    receta = insp.batch.lote.receta
    return receta.nombre_receta if receta else None


def _serializar(insp: Inspeccion) -> InspeccionOut:
    """Convierte una inspección ORM en el esquema de salida de la API."""
    return InspeccionOut(
        id_inspeccion=insp.id_inspeccion, id_batch=insp.id_batch, nombre_carpeta=insp.nombre_carpeta,
        numero_trigger=insp.numero_trigger, angulo=insp.angulo, estado=insp.estado,
        fecha_hora=insp.fecha_hora, observacion=insp.observacion,
        codigo_lote=insp.batch.lote.codigo_lote, numero_batch=insp.batch.numero_batch,
        nombre_receta=_nombre_receta(insp), confianza_angulo=insp.confianza_angulo,
    )


def _cargar(db: Session):
    """Consulta base de inspecciones con batch, lote y receta precargados (evita consultas N+1)."""
    return db.query(Inspeccion).options(joinedload(Inspeccion.batch).joinedload(Batch.lote).joinedload(Lote.receta))


@router.get("/ultima", response_model=Optional[InspeccionOut])
def ultima_inspeccion(db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    """Devuelve la última barra inspeccionada, o None si aún no hay datos (UC-05)."""
    insp = _cargar(db).order_by(Inspeccion.fecha_hora.desc(), Inspeccion.id_inspeccion.desc()).first()
    return _serializar(insp) if insp else None


@router.get("", response_model=List[InspeccionOut])
def listar_inspecciones(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    fecha_desde: Optional[datetime] = Query(default=None),
    fecha_hasta: Optional[datetime] = Query(default=None),
    codigo_lote: Optional[str] = Query(default=None, max_length=50),
    nombre_receta: Optional[str] = Query(default=None, max_length=50),
    estado: Optional[str] = Query(default=None, max_length=20),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    """Lista inspecciones con filtros y paginación (UC-06 y UC-09).
    El Operador solo ve las últimas 8 horas; los demás roles pueden filtrar por fechas."""
    if estado is not None and estado not in C.ESTADOS_VALIDOS:
        raise HTTPException(status_code=422, detail="Estado inválido")
    q = _cargar(db)
    if codigo_lote or nombre_receta:
        # Solo se une con batches/lotes si el filtro lo necesita: el JOIN innecesario hacía que
        # el historial sin filtros tardara ~5 s con 1 M de filas (ver Modelo_de_datos_ES3, sección 7).
        q = q.join(Batch).join(Lote)
    if current_user.rol.nombre_rol == C.ROL_OPERADOR:
        # Vista por rol: el Operador solo ve el turno actual (últimas 8 h).
        q = q.filter(Inspeccion.fecha_hora >= ahora_local() - timedelta(hours=8))
    else:
        if fecha_desde:
            q = q.filter(Inspeccion.fecha_hora >= fecha_desde)
        if fecha_hasta:
            q = q.filter(Inspeccion.fecha_hora <= fecha_hasta)
    if codigo_lote:
        q = q.filter(Lote.codigo_lote == codigo_lote)
    if nombre_receta:
        q = q.join(Receta, Lote.id_receta == Receta.id_receta).filter(Receta.nombre_receta == nombre_receta)
    if estado:
        q = q.filter(Inspeccion.estado == estado)
    filas = q.order_by(Inspeccion.fecha_hora.desc(), Inspeccion.id_inspeccion.desc()).offset(offset).limit(limit).all()
    return [_serializar(i) for i in filas]


def _inspeccion_o_404(db: Session, id_inspeccion: int) -> Inspeccion:
    """Busca una inspección por id o responde 404."""
    insp = _cargar(db).filter(Inspeccion.id_inspeccion == id_inspeccion).first()
    if not insp:
        raise HTTPException(status_code=404, detail=C.MSG_INSPECCION_NO_ENCONTRADA)
    return insp


def _ruta_evidencia(insp: Inspeccion):
    """Resuelve el PNG de resultado y evita path traversal fuera de EVIDENCE_DIR."""
    if not insp.ruta_evidencia:
        return None
    base = settings.evidence_dir
    candidato = (base / insp.ruta_evidencia / ARCHIVO_RESULTADO).resolve()
    if base not in candidato.parents or not candidato.is_file():
        return None
    return candidato


@router.get("/{id_inspeccion}", response_model=InspeccionDetalle)
def detalle_inspeccion(id_inspeccion: int, db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    """Devuelve el detalle de una inspección con el metricas.json crudo (UC-10)."""
    insp = _inspeccion_o_404(db, id_inspeccion)
    base = _serializar(insp).model_dump()
    return InspeccionDetalle(**base, metricas_json=insp.metricas_json,
                             tiene_evidencia=_ruta_evidencia(insp) is not None)


@router.get("/{id_inspeccion}/evidencia")
def evidencia_inspeccion(id_inspeccion: int, db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    """Entrega la imagen resultado_analisis.png de una inspección, o 404 si no existe."""
    ruta = _ruta_evidencia(_inspeccion_o_404(db, id_inspeccion))
    if ruta is None:
        raise HTTPException(status_code=404, detail="La inspección no tiene evidencia disponible")
    return FileResponse(ruta, media_type="image/png")
