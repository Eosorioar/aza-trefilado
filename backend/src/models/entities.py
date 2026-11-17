"""
Entidades ORM v2 — Jerarquía real de AZA:
Lote (día de producción) 1─N Batch (corrida continua) 1─N Inspeccion
(una carpeta Trigger = una barra). Receta única por Lote (una línea de
producción). Ver docs de diseño (modelo conceptual/lógico).
"""
from sqlalchemy import (
    Column, Integer, String, Double, Boolean, DateTime, Date, ForeignKey,
    UniqueConstraint, Text, JSON, Index,
)
from sqlalchemy.orm import relationship

from src.core.database import Base
from src.core.timeutil import ahora_local


class Rol(Base):
    """Rol de usuario: Operador, Supervisor, Gerencia o Administrador."""
    __tablename__ = "roles"
    id_rol = Column(Integer, primary_key=True, autoincrement=True)
    nombre_rol = Column(String(30), unique=True, nullable=False)
    descripcion = Column(String(200), nullable=True)
    usuarios = relationship("Usuario", back_populates="rol")


class Usuario(Base):
    """Usuario del sistema, con control de intentos fallidos, bloqueo y versión de token."""
    __tablename__ = "usuarios"
    id_usuario = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    id_rol = Column(Integer, ForeignKey("roles.id_rol"), nullable=False)
    activo = Column(Boolean, default=True, nullable=False)
    fecha_creacion = Column(DateTime, default=ahora_local, nullable=False)
    intentos_fallidos = Column(Integer, default=0, nullable=False)
    bloqueado_hasta = Column(DateTime, nullable=True)
    token_version = Column(Integer, default=0, nullable=False)
    rol = relationship("Rol", back_populates="usuarios")


class Receta(Base):
    """Receta por espesor de alambrón, con los límites de ángulo que definen APROBADO o RECHAZADO."""
    __tablename__ = "recetas"
    id_receta = Column(Integer, primary_key=True, autoincrement=True)
    nombre_receta = Column(String(50), unique=True, nullable=False)
    espesor_mm = Column(Double, nullable=False)          # 5.5 | 8 | 16
    materialidad = Column(String(50), nullable=True)
    limite_min = Column(Double, nullable=False)
    limite_max = Column(Double, nullable=False)
    frame_util_inicio = Column(Integer, nullable=True)  # ventana útil de frames según espesor
    frame_util_fin = Column(Integer, nullable=True)
    activa = Column(Boolean, default=True, nullable=False)
    lotes = relationship("Lote", back_populates="receta")


class Lote(Base):
    """Un lote = un día de producción (se crea con el primer Trigger del día)."""
    __tablename__ = "lotes"
    id_lote = Column(Integer, primary_key=True, autoincrement=True)
    codigo_lote = Column(String(50), unique=True, nullable=False)  # L-YYYYMMDD
    fecha_produccion = Column(Date, unique=True, nullable=False)
    id_receta = Column(Integer, ForeignKey("recetas.id_receta"), nullable=True)
    estado_lote = Column(String(20), default="EN_CURSO", nullable=False)
    fecha_creacion = Column(DateTime, default=ahora_local, nullable=False)
    receta = relationship("Receta", back_populates="lotes")
    batches = relationship("Batch", back_populates="lote", cascade="all, delete-orphan")
    alarmas = relationship("AlarmaEvento", back_populates="lote")


class Batch(Base):
    """Corrida continua de barras; se abre uno nuevo tras N min sin triggers."""
    __tablename__ = "batches"
    id_batch = Column(Integer, primary_key=True, autoincrement=True)
    id_lote = Column(Integer, ForeignKey("lotes.id_lote"), nullable=False)
    numero_batch = Column(Integer, nullable=False)
    fecha_inicio = Column(DateTime, nullable=False)
    fecha_fin = Column(DateTime, nullable=False)
    lote = relationship("Lote", back_populates="batches")
    inspecciones = relationship("Inspeccion", back_populates="batch")
    __table_args__ = (UniqueConstraint("id_lote", "numero_batch", name="uq_lote_numero_batch"),)


class Inspeccion(Base):
    """Una carpeta Trigger_NNNN_YYYYMMDD_HHMMSS = una barra inspeccionada."""
    __tablename__ = "inspecciones"
    id_inspeccion = Column(Integer, primary_key=True, autoincrement=True)
    id_batch = Column(Integer, ForeignKey("batches.id_batch"), nullable=False)
    id_operador = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    nombre_carpeta = Column(String(60), unique=True, nullable=False)   # clave natural (idempotencia)
    numero_trigger = Column(Integer, nullable=False)
    fecha_hora = Column(DateTime, nullable=False)
    angulo = Column(Double, nullable=False)
    confianza_angulo = Column(Double, nullable=True)
    confianza_salida = Column(Double, nullable=True)
    total_frames = Column(Integer, nullable=True)
    estado = Column(String(20), nullable=False)
    observacion = Column(String(500), nullable=True)
    metricas_json = Column(JSON, nullable=True)       # dato NO estructurado: metricas.json crudo
    ruta_evidencia = Column(String(255), nullable=True)  # carpeta con imágenes/resultado
    batch = relationship("Batch", back_populates="inspecciones")
    operador = relationship("Usuario", foreign_keys=[id_operador])
    alarmas = relationship("AlarmaEvento", back_populates="inspeccion")
    # Índices alineados con sql/02 y sql/08 (medidos con EXPLAIN sobre ~1 M de inspecciones).
    __table_args__ = (
        Index("ix_insp_fecha", "fecha_hora"),                      # orden "fecha DESC, id DESC" del monitor
        Index("ix_insp_batch", "id_batch", "fecha_hora"),          # racha de rechazos y trazabilidad por batch
        Index("ix_insp_estado_fecha", "estado", "fecha_hora"),     # historial filtrado por estado
        Index("ix_insp_cobertura", "fecha_hora", "estado", "angulo"),  # dashboard resuelto solo con el índice
    )


class AlarmaEvento(Base):
    """Registro de alarma (solo registro; no interviene el proceso)."""
    __tablename__ = "alarmas_eventos"
    id_alarma = Column(Integer, primary_key=True, autoincrement=True)
    id_lote = Column(Integer, ForeignKey("lotes.id_lote"), nullable=False)
    id_batch = Column(Integer, ForeignKey("batches.id_batch"), nullable=True)
    id_inspeccion = Column(Integer, ForeignKey("inspecciones.id_inspeccion"), nullable=True)
    tipo_alarma = Column(String(50), nullable=False)
    descripcion = Column(String(300), nullable=True)
    angulo = Column(Double, nullable=True)
    id_operador = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_hora = Column(DateTime, default=ahora_local, nullable=False)
    reconocida_por = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_reconocimiento = Column(DateTime, nullable=True)
    comentario = Column(String(300), nullable=True)
    __table_args__ = (Index("ix_alarma_fecha", "fecha_hora"),)
    lote = relationship("Lote", back_populates="alarmas")
    inspeccion = relationship("Inspeccion", back_populates="alarmas")
    operador = relationship("Usuario", foreign_keys=[id_operador])
    reconocedor = relationship("Usuario", foreign_keys=[reconocida_por])


class LogAuditoria(Base):
    """Evento de auditoría: quién hizo qué, sobre qué entidad, cuándo y desde qué IP."""
    __tablename__ = "log_auditoria"
    id_log = Column(Integer, primary_key=True, autoincrement=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    accion = Column(String(50), nullable=False)
    entidad_afectada = Column(String(50), nullable=False)
    id_entidad_afectada = Column(Integer, nullable=True)
    fecha_hora = Column(DateTime, default=ahora_local, nullable=False)
    detalle = Column(Text, nullable=True)
    ip_origen = Column(String(45), nullable=True)
    usuario = relationship("Usuario", foreign_keys=[id_usuario])
    __table_args__ = (
        Index("ix_log_fecha", "fecha_hora"),
        Index("ix_log_usuario_fecha", "id_usuario", "fecha_hora"),   # auditoría filtrada por usuario
        Index("ix_log_accion_fecha", "accion", "fecha_hora"),        # auditoría filtrada por acción
    )


class ConfiguracionAlarma(Base):
    """Configuración de la alarma, como el umbral de rechazos consecutivos."""
    __tablename__ = "configuracion_alarma"
    id_config = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(50), unique=True, nullable=False)
    umbral_rechazos_consecutivos = Column(Integer, nullable=False)
    activa = Column(Boolean, default=True, nullable=False)
    actualizado_por = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
