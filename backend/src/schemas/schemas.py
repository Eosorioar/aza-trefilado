"""Contratos de entrada/salida (Pydantic v2) con validación estricta de
entradas (OWASP ASVS V5): longitudes, rangos y patrones."""
from datetime import datetime, date
from typing import Optional, List, Any, Dict

from pydantic import BaseModel, Field, ConfigDict, field_validator

from src.core.constants import PATRON_CARPETA

USERNAME_PATTERN = r"^[A-Za-z0-9_.-]{3,50}$"


class Token(BaseModel):
    """Respuesta del login: token de acceso, rol y nombre de usuario."""
    access_token: str
    token_type: str = "bearer"  # noqa: S105
    rol: str
    username: str


class CambioPassword(BaseModel):
    """Datos para cambiar la contraseña propia."""
    password_actual: str = Field(min_length=1, max_length=128)
    password_nueva: str = Field(min_length=1, max_length=128)


class UsuarioCreate(BaseModel):
    """Datos para crear un usuario."""
    username: str = Field(pattern=USERNAME_PATTERN)
    password: str = Field(max_length=128)
    rol: str


class UsuarioOut(BaseModel):
    """Usuario tal como lo devuelve la API (nunca incluye el hash)."""
    id_usuario: int
    username: str
    activo: bool
    fecha_creacion: datetime
    rol: str

    @classmethod
    def from_orm_custom(cls, u):
        """Construye el esquema de salida a partir de un usuario ORM con su rol."""
        return cls(id_usuario=u.id_usuario, username=u.username, activo=u.activo,
                   fecha_creacion=u.fecha_creacion, rol=u.rol.nombre_rol)


class UsuarioUpdate(BaseModel):
    """Cambios permitidos sobre un usuario: activo, rol o contraseña."""
    activo: Optional[bool] = None
    rol: Optional[str] = None
    password: Optional[str] = Field(default=None, max_length=128)


class RecetaCreate(BaseModel):
    """Datos para crear una receta."""
    nombre_receta: str = Field(min_length=1, max_length=50)
    espesor_mm: float = Field(gt=0, le=50)
    materialidad: Optional[str] = Field(default=None, max_length=50)
    limite_min: float = Field(ge=0, le=360)
    limite_max: float = Field(ge=0, le=360)
    frame_util_inicio: Optional[int] = Field(default=None, ge=0)
    frame_util_fin: Optional[int] = Field(default=None, ge=0)
    activa: bool = True


class RecetaOut(BaseModel):
    """Receta tal como la devuelve la API."""
    model_config = ConfigDict(from_attributes=True)
    id_receta: int
    nombre_receta: str
    espesor_mm: float
    materialidad: Optional[str] = None
    limite_min: float
    limite_max: float
    frame_util_inicio: Optional[int] = None
    frame_util_fin: Optional[int] = None
    activa: bool


class RecetaUpdate(BaseModel):
    """Cambios permitidos sobre una receta."""
    limite_min: Optional[float] = Field(default=None, ge=0, le=360)
    limite_max: Optional[float] = Field(default=None, ge=0, le=360)
    activa: Optional[bool] = None


class LoteOut(BaseModel):
    """Lote (día de producción) tal como lo devuelve la API."""
    model_config = ConfigDict(from_attributes=True)
    id_lote: int
    codigo_lote: str
    fecha_produccion: date
    id_receta: Optional[int] = None
    estado_lote: str


class LoteRecetaUpdate(BaseModel):
    """Receta que se asigna a un lote."""
    id_receta: int


class BatchOut(BaseModel):
    """Batch (corrida continua) tal como lo devuelve la API."""
    model_config = ConfigDict(from_attributes=True)
    id_batch: int
    numero_batch: int
    fecha_inicio: datetime
    fecha_fin: datetime


class MetricasIn(BaseModel):
    """Los 14 campos reales de metricas.json del sistema de captura de AZA."""
    model_config = ConfigDict(extra="ignore")
    total_frames: Optional[int] = Field(default=None, ge=0, le=100000)
    scene: Optional[str] = Field(default=None, max_length=50)
    mean_background: Optional[float] = None
    first_exit_frame: Optional[int] = Field(default=None, ge=0)
    exit_confidence: Optional[float] = Field(default=None, ge=0, le=1)
    circle_cx: Optional[float] = None
    circle_cy: Optional[float] = None
    circle_radius: Optional[float] = None
    circle_method: Optional[str] = Field(default=None, max_length=50)
    circle_support_frames: Optional[int] = Field(default=None, ge=0)
    angle_frame: Optional[int] = Field(default=None, ge=0)
    exit_angle_deg: Optional[float] = Field(default=None, ge=0, lt=360)
    angle_confidence: Optional[float] = Field(default=None, ge=0, le=1)
    diagnostic_path: Optional[str] = Field(default=None, max_length=255)


class InspeccionCreate(BaseModel):
    """Carga que envía el Sistema de Captura: nombre de carpeta Trigger y metricas.json."""
    nombre_carpeta: str = Field(pattern=PATRON_CARPETA, description="Trigger_NNNN_YYYYMMDD_HHMMSS")
    metricas: MetricasIn
    nombre_receta: Optional[str] = Field(default=None, max_length=50)
    id_operador: Optional[int] = None
    observacion: Optional[str] = Field(default=None, max_length=500)

    @field_validator("metricas")
    @classmethod
    def angulo_obligatorio(cls, v: MetricasIn):
        """Exige que metricas.json traiga exit_angle_deg, que define el estado de la inspección."""
        if v.exit_angle_deg is None:
            raise ValueError("metricas.exit_angle_deg es obligatorio")
        return v


class InspeccionOut(BaseModel):
    """Inspección resumida para listados."""
    id_inspeccion: int
    id_batch: int
    nombre_carpeta: str
    numero_trigger: int
    angulo: float
    estado: str
    fecha_hora: datetime
    observacion: Optional[str] = None
    codigo_lote: str
    numero_batch: int
    nombre_receta: Optional[str] = None
    confianza_angulo: Optional[float] = None


class InspeccionDetalle(InspeccionOut):
    """Inspección con el metricas.json crudo y la indicación de si tiene evidencia."""
    metricas_json: Optional[Dict[str, Any]] = None
    tiene_evidencia: bool = False


class InspeccionCreateResponse(BaseModel):
    """Respuesta de la ingesta: estado, si se creó, alarma generada, lote y batch."""
    id_inspeccion: int
    estado: str
    creada: bool
    alarma_generada: bool
    id_alarma: Optional[int] = None
    codigo_lote: str
    numero_batch: int


class AlarmaOut(BaseModel):
    """Alarma con su lote, batch y datos de reconocimiento."""
    id_alarma: int
    id_lote: int
    codigo_lote: str
    numero_batch: Optional[int] = None
    id_inspeccion: Optional[int] = None
    tipo_alarma: str
    descripcion: Optional[str] = None
    angulo: Optional[float] = None
    fecha_hora: datetime
    reconocida_por: Optional[int] = None
    fecha_reconocimiento: Optional[datetime] = None
    comentario: Optional[str] = None


class ReconocerAlarma(BaseModel):
    """Comentario opcional al reconocer una alarma."""
    comentario: Optional[str] = Field(default=None, max_length=300)


class ConfiguracionAlarmaUpdate(BaseModel):
    """Cambios permitidos sobre la configuración de alarma."""
    umbral_rechazos_consecutivos: Optional[int] = Field(default=None, ge=1, le=100)
    activa: Optional[bool] = None


class ConfiguracionAlarmaOut(BaseModel):
    """Configuración de alarma tal como la devuelve la API."""
    model_config = ConfigDict(from_attributes=True)
    id_config: int
    nombre: str
    umbral_rechazos_consecutivos: int
    activa: bool


class DashboardOut(BaseModel):
    """KPI del dashboard: totales, tasas, alarmas y series de tendencia y producción."""
    total_inspecciones: int
    total_aprobados: int
    total_rechazados: int
    total_sin_receta: int
    tasa_aprobacion: float
    tasa_rechazo: float
    total_batches: int
    total_alarmas: int
    alarmas_pendientes: int
    tendencia_angulo: List[dict]
    produccion_por_receta: List[dict]


class LogAuditoriaOut(BaseModel):
    """Evento de auditoría tal como lo devuelve la API."""
    model_config = ConfigDict(from_attributes=True)
    id_log: int
    id_usuario: Optional[int] = None
    accion: str
    entidad_afectada: str
    id_entidad_afectada: Optional[int] = None
    fecha_hora: datetime
    detalle: Optional[str] = None
    ip_origen: Optional[str] = None
