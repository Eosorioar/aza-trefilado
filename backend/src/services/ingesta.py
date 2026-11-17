"""
Servicio de ingesta: convierte una carpeta Trigger + metricas.json en
Lote(día) → Batch(corrida) → Inspección(barra), calcula el estado y evalúa
alarmas. Idempotente por clave natural (nombre de carpeta).
"""
import random
import re
import time
from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional, Tuple

from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.constants import PATRON_CARPETA, ESTADO_SIN_RECETA
from src.domain.agrupacion import requiere_nuevo_batch
from src.domain.calculo_estado import calcular_estado
from src.domain.motor_alarmas import (
    evaluar_rechazos_consecutivos, construir_descripcion_alarma, TIPO_RECHAZOS_CONSECUTIVOS,
)
from src.models.entities import Lote, Batch, Inspeccion, Receta, AlarmaEvento, ConfiguracionAlarma
from src.schemas.schemas import InspeccionCreate


# Reintentos ante conflictos de concurrencia en MariaDB (ES3, hallazgo H-11 de la prueba de carga):
# 1020 = fila modificada por otra transacción desde la lectura (aislamiento de instantánea, MariaDB >= 11.6),
# 1213 = deadlock, 1205 = tiempo de espera de bloqueo agotado.
MAX_INTENTOS_INGESTA = 5
PAUSA_BASE_SEGUNDOS = 0.05  # espera aleatoria creciente entre reintentos, para que los hilos no choquen de nuevo a la vez
CODIGOS_CONFLICTO_CONCURRENCIA = {1020, 1205, 1213}


@dataclass
class ResultadoIngesta:
    """Resultado de ingestar una carpeta: inspección, lote, batch, si se creó y la alarma generada."""
    inspeccion: Inspeccion
    lote: Lote
    batch: Batch
    creada: bool
    alarma: Optional[AlarmaEvento] = None


def parsear_carpeta(nombre: str) -> Tuple[int, datetime]:
    """Extrae el número de trigger y la fecha del nombre Trigger_NNNN_YYYYMMDD_HHMMSS."""
    m = re.match(PATRON_CARPETA, nombre)
    if not m:
        raise ValueError(f"Nombre de carpeta inválido: {nombre}")
    return int(m.group(1)), datetime.strptime(m.group(2) + m.group(3), "%Y%m%d%H%M%S")


def _buscar_receta(db: Session, nombre: Optional[str]) -> Optional[Receta]:
    """Busca una receta activa por nombre; devuelve None si no se indica o no existe."""
    if not nombre:
        return None
    return db.query(Receta).filter(Receta.nombre_receta == nombre, Receta.activa.is_(True)).first()


def _bloquear_lote(db: Session, dia: date) -> Optional[Lote]:
    """Lee el lote del día con bloqueo de escritura (SELECT ... FOR UPDATE).

    Es la PRIMERA lectura de la transacción, a propósito: así las ingestas simultáneas del mismo día
    hacen cola en esta fila en lugar de chocar entre sí. Con el aislamiento por instantánea de MariaDB
    >= 11.6 (innodb_snapshot_isolation), tomar el bloqueo después de otra lectura provocaba el error 1020
    (hallazgo H-11). En SQLite (pruebas) el bloqueo no existe y la cláusula se omite."""
    return db.query(Lote).filter(Lote.fecha_produccion == dia).with_for_update().first()


def _obtener_lote(db: Session, dia: date, receta: Optional[Receta], lote: Optional[Lote]) -> Lote:
    """Devuelve el lote del día (código L-YYYYMMDD), ya bloqueado, o lo crea si es la primera ingesta del día."""
    if lote:
        if lote.id_receta is None and receta:
            lote.id_receta = receta.id_receta
        return lote
    lote = Lote(codigo_lote=f"L-{dia:%Y%m%d}", fecha_produccion=dia,
                id_receta=receta.id_receta if receta else None)
    db.add(lote)
    db.flush()
    return lote


def _obtener_batch(db: Session, lote: Lote, fecha: datetime) -> Batch:
    """Devuelve el batch en curso o crea uno nuevo si pasó el tiempo de corte sin triggers."""
    ultimo = (db.query(Batch).filter(Batch.id_lote == lote.id_lote)
              .order_by(Batch.numero_batch.desc()).first())
    if ultimo and not requiere_nuevo_batch(ultimo.fecha_fin, fecha, settings.batch_gap_minutes):
        ultimo.fecha_fin = max(ultimo.fecha_fin, fecha)
        ultimo.fecha_inicio = min(ultimo.fecha_inicio, fecha)
        return ultimo
    batch = Batch(id_lote=lote.id_lote, numero_batch=(ultimo.numero_batch + 1) if ultimo else 1,
                  fecha_inicio=fecha, fecha_fin=fecha)
    db.add(batch)
    db.flush()
    return batch


def _umbral_activo(db: Session) -> int:
    """Devuelve el umbral de rechazos consecutivos configurado, o el valor por defecto."""
    cfg = db.query(ConfiguracionAlarma).filter(ConfiguracionAlarma.activa.is_(True)).first()
    return cfg.umbral_rechazos_consecutivos if cfg else settings.alarm_threshold


def _evaluar_alarma(db: Session, lote: Lote, batch: Batch, insp: Inspeccion) -> Optional[AlarmaEvento]:
    """Crea una alarma si la inspección completa una racha de rechazos consecutivos en el batch."""
    umbral = _umbral_activo(db)
    recientes = (db.query(Inspeccion.estado).filter(Inspeccion.id_batch == batch.id_batch)
                 .order_by(Inspeccion.fecha_hora.desc(), Inspeccion.id_inspeccion.desc())
                 .limit(umbral + 1).all())
    if not evaluar_rechazos_consecutivos([r[0] for r in recientes], umbral):
        return None
    alarma = AlarmaEvento(
        id_lote=lote.id_lote, id_batch=batch.id_batch, id_inspeccion=insp.id_inspeccion,
        tipo_alarma=TIPO_RECHAZOS_CONSECUTIVOS, angulo=insp.angulo, id_operador=insp.id_operador,
        descripcion=construir_descripcion_alarma(umbral, lote.codigo_lote, batch.numero_batch, insp.angulo),
    )
    db.add(alarma)
    return alarma


def _es_conflicto_concurrencia(exc: Exception) -> bool:
    """Indica si el error es un conflicto entre transacciones simultáneas que conviene reintentar:
    código de MariaDB 1020/1205/1213 o violación de unicidad por creación simultánea del mismo lote/carpeta."""
    if isinstance(exc, IntegrityError):
        return True
    codigo = getattr(getattr(exc, "orig", None), "args", (None,))[0]
    return isinstance(exc, OperationalError) and codigo in CODIGOS_CONFLICTO_CONCURRENCIA


def _esperar(intento: int) -> None:
    """Pausa aleatoria que crece con el número de intento (evita que los reintentos choquen todos a la vez)."""
    time.sleep(random.SystemRandom().uniform(0, PAUSA_BASE_SEGUNDOS * intento))


def ingestar(db: Session, datos: InspeccionCreate) -> ResultadoIngesta:
    """Registra una inspección de forma idempotente (UC-04), reintentando si otra transacción
    modificó en paralelo el mismo lote/batch. Es seguro reintentar: la operación es idempotente
    por nombre de carpeta, así que un reintento nunca duplica la inspección."""
    for intento in range(1, MAX_INTENTOS_INGESTA + 1):
        try:
            return _ingestar_una_vez(db, datos)
        except (OperationalError, IntegrityError) as exc:
            db.rollback()
            if intento == MAX_INTENTOS_INGESTA or not _es_conflicto_concurrencia(exc):
                raise
            _esperar(intento)


def _ingestar_una_vez(db: Session, datos: InspeccionCreate) -> ResultadoIngesta:
    """Un intento de ingesta (UC-04): lote, batch, estado y alarma.
    Reenviar la misma carpeta devuelve la inspección existente sin duplicar."""
    numero, fecha = parsear_carpeta(datos.nombre_carpeta)
    lote = _bloquear_lote(db, fecha.date())  # primera lectura: bloquea el lote del día (ver su docstring)
    existente = db.query(Inspeccion).filter(Inspeccion.nombre_carpeta == datos.nombre_carpeta).first()
    if existente:
        return ResultadoIngesta(existente, existente.batch.lote, existente.batch, creada=False)

    receta = _buscar_receta(db, datos.nombre_receta)
    lote = _obtener_lote(db, fecha.date(), receta, lote)
    receta_lote = db.get(Receta, lote.id_receta) if lote.id_receta else None
    batch = _obtener_batch(db, lote, fecha)

    m = datos.metricas
    estado = ESTADO_SIN_RECETA if receta_lote is None else calcular_estado(
        m.exit_angle_deg, receta_lote.limite_min, receta_lote.limite_max)
    insp = Inspeccion(
        id_batch=batch.id_batch, id_operador=datos.id_operador, nombre_carpeta=datos.nombre_carpeta,
        numero_trigger=numero, fecha_hora=fecha, angulo=m.exit_angle_deg, estado=estado,
        confianza_angulo=m.angle_confidence, confianza_salida=m.exit_confidence,
        total_frames=m.total_frames, observacion=datos.observacion,
        metricas_json=m.model_dump(), ruta_evidencia=f"{fecha:%Y%m%d}/{datos.nombre_carpeta}",
    )
    db.add(insp)
    db.flush()
    alarma = _evaluar_alarma(db, lote, batch, insp)
    db.commit()
    db.refresh(insp)
    return ResultadoIngesta(insp, lote, batch, creada=True, alarma=alarma)
