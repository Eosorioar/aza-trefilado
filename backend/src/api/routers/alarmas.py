"""Alarmas (HU04): solo registro. Reconocimiento con usuario, hora y comentario."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session, joinedload

from src.api.deps import get_current_user, require_roles, client_ip
from src.core import constants as C
from src.core.database import get_db
from src.core.timeutil import ahora_local
from src.models.entities import AlarmaEvento, ConfiguracionAlarma, Usuario, Inspeccion
from src.schemas.schemas import AlarmaOut, ConfiguracionAlarmaOut, ConfiguracionAlarmaUpdate, ReconocerAlarma
from src.services import auditoria

router = APIRouter(prefix="/alarmas", tags=["Alarmas"])


def _a_salida(a: AlarmaEvento) -> AlarmaOut:
    """Convierte una alarma ORM en su esquema de salida con lote y batch."""
    return AlarmaOut(
        id_alarma=a.id_alarma, id_lote=a.id_lote, codigo_lote=a.lote.codigo_lote,
        numero_batch=a.inspeccion.batch.numero_batch if a.inspeccion else None,
        id_inspeccion=a.id_inspeccion, tipo_alarma=a.tipo_alarma, descripcion=a.descripcion,
        angulo=a.angulo, fecha_hora=a.fecha_hora, reconocida_por=a.reconocida_por,
        fecha_reconocimiento=a.fecha_reconocimiento, comentario=a.comentario,
    )


@router.get("", response_model=List[AlarmaOut])
def listar_alarmas(db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user),
                   solo_pendientes: bool = False):
    """Lista las alarmas, de la más reciente a la más antigua; opcionalmente solo las pendientes."""
    q = (db.query(AlarmaEvento)
         .options(joinedload(AlarmaEvento.lote), joinedload(AlarmaEvento.inspeccion).joinedload(Inspeccion.batch))
         .order_by(AlarmaEvento.fecha_hora.desc(), AlarmaEvento.id_alarma.desc()))
    if solo_pendientes:
        q = q.filter(AlarmaEvento.reconocida_por.is_(None))
    return [_a_salida(a) for a in q.all()]


@router.patch("/{id_alarma}/reconocer", response_model=AlarmaOut)
def reconocer_alarma(id_alarma: int, request: Request, payload: Optional[ReconocerAlarma] = None,
                     db: Session = Depends(get_db),
                     user: Usuario = Depends(require_roles(C.ROL_OPERADOR, C.ROL_SUPERVISOR, C.ROL_ADMIN))):
    """Reconoce una alarma pendiente guardando usuario, hora y comentario (UC-08).
    Responde 404 si no existe y 409 si ya estaba reconocida."""
    alarma = db.get(AlarmaEvento, id_alarma)
    if not alarma:
        raise HTTPException(status_code=404, detail=C.MSG_ALARMA_NO_ENCONTRADA)
    if alarma.reconocida_por is not None:
        raise HTTPException(status_code=409, detail="La alarma ya fue reconocida")
    alarma.reconocida_por = user.id_usuario
    alarma.fecha_reconocimiento = ahora_local()
    alarma.comentario = payload.comentario if payload else None
    db.commit()
    auditoria.registrar(db, C.ACC_RECONOCER, C.ENT_ALARMA, user.id_usuario, id_alarma, None, client_ip(request))
    db.refresh(alarma)
    return _a_salida(alarma)


@router.get("/configuracion", response_model=List[ConfiguracionAlarmaOut])
def obtener_configuracion(db: Session = Depends(get_db), _admin=Depends(require_roles(C.ROL_ADMIN))):
    """Lista la configuración de alarmas (solo Administrador)."""
    return db.query(ConfiguracionAlarma).all()


@router.patch("/configuracion/{id_config}", response_model=ConfiguracionAlarmaOut)
def actualizar_configuracion(id_config: int, payload: ConfiguracionAlarmaUpdate, db: Session = Depends(get_db),
                             admin: Usuario = Depends(require_roles(C.ROL_ADMIN))):
    """Actualiza el umbral u otros campos de la configuración de alarmas (UC-20) y lo audita."""
    config = db.get(ConfiguracionAlarma, id_config)
    if not config:
        raise HTTPException(status_code=404, detail="Configuración no encontrada")
    data = payload.model_dump(exclude_unset=True)
    for campo, valor in data.items():
        setattr(config, campo, valor)
    config.actualizado_por = admin.id_usuario
    db.commit()
    db.refresh(config)
    auditoria.registrar(db, C.ACC_EDITAR, C.ENT_CONFIG, admin.id_usuario, config.id_config, str(data))
    return config
