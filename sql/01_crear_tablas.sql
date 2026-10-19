-- =====================================================================
-- 01_crear_tablas.sql : estructura de las 9 tablas (solo columnas/tipos).
-- Las llaves primarias, únicas y foráneas se aplican en scripts separados
-- (02 y 03) para poder ejecutarlas, revertirlas y evidenciarlas por separado.
-- =====================================================================
USE aza_trefilado;

CREATE TABLE roles (
  id_rol        INT          NOT NULL,
  nombre_rol    VARCHAR(30)  NOT NULL,
  descripcion   VARCHAR(200) NULL
) ENGINE=InnoDB;

CREATE TABLE usuarios (
  id_usuario        INT          NOT NULL,
  username          VARCHAR(50)  NOT NULL,
  password_hash     VARCHAR(255) NOT NULL,          -- bcrypt con sal; nunca texto plano
  id_rol            INT          NOT NULL,
  activo            TINYINT(1)   NOT NULL DEFAULT 1,
  fecha_creacion    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  intentos_fallidos INT          NOT NULL DEFAULT 0,
  bloqueado_hasta   DATETIME     NULL,
  token_version     INT          NOT NULL DEFAULT 0  -- invalida JWT al cambiar clave/rol
) ENGINE=InnoDB;

CREATE TABLE recetas (
  id_receta         INT          NOT NULL,
  nombre_receta     VARCHAR(50)  NOT NULL,
  espesor_mm        DOUBLE       NOT NULL,           -- 5.5 | 8 | 16
  materialidad      VARCHAR(50)  NULL,
  limite_min        DOUBLE       NOT NULL,           -- ángulo mínimo aceptable (grados)
  limite_max        DOUBLE       NOT NULL,           -- ángulo máximo aceptable (grados)
  frame_util_inicio INT          NULL,               -- ventana útil de frames según espesor
  frame_util_fin    INT          NULL,
  activa            TINYINT(1)   NOT NULL DEFAULT 1
) ENGINE=InnoDB;

CREATE TABLE lotes (
  id_lote           INT          NOT NULL,
  codigo_lote       VARCHAR(50)  NOT NULL,           -- L-YYYYMMDD
  fecha_produccion  DATE         NOT NULL,           -- un lote = un día de producción
  id_receta         INT          NULL,               -- una receta por día (NULL = SIN RECETA)
  estado_lote       VARCHAR(20)  NOT NULL DEFAULT 'EN_CURSO',
  fecha_creacion    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE batches (
  id_batch      INT      NOT NULL,
  id_lote       INT      NOT NULL,
  numero_batch  INT      NOT NULL,                   -- correlativo dentro del lote
  fecha_inicio  DATETIME NOT NULL,
  fecha_fin     DATETIME NOT NULL                    -- corrida continua; cierra tras 30 min sin triggers
) ENGINE=InnoDB;

CREATE TABLE inspecciones (
  id_inspeccion    INT          NOT NULL,
  id_batch         INT          NOT NULL,
  id_operador      INT          NULL,
  nombre_carpeta   VARCHAR(60)  NOT NULL,            -- Trigger_NNNN_YYYYMMDD_HHMMSS (clave natural)
  numero_trigger   INT          NOT NULL,
  fecha_hora       DATETIME     NOT NULL,
  angulo           DOUBLE       NOT NULL,            -- exit_angle_deg
  confianza_angulo DOUBLE       NULL,
  confianza_salida DOUBLE       NULL,
  total_frames     INT          NULL,
  estado           VARCHAR(20)  NOT NULL,            -- APROBADO | RECHAZADO | SIN RECETA
  observacion      VARCHAR(500) NULL,
  metricas_json    LONGTEXT     NULL,                -- DATO NO ESTRUCTURADO: metricas.json crudo (JSON)
  ruta_evidencia   VARCHAR(255) NULL                 -- DATO NO ESTRUCTURADO: carpeta con imágenes/PNG
) ENGINE=InnoDB;

CREATE TABLE alarmas_eventos (
  id_alarma            INT          NOT NULL,
  id_lote              INT          NOT NULL,
  id_batch             INT          NULL,
  id_inspeccion        INT          NULL,
  tipo_alarma          VARCHAR(50)  NOT NULL,
  descripcion          VARCHAR(300) NULL,
  angulo               DOUBLE       NULL,
  id_operador          INT          NULL,
  fecha_hora           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  reconocida_por       INT          NULL,
  fecha_reconocimiento DATETIME     NULL,
  comentario           VARCHAR(300) NULL
) ENGINE=InnoDB;

CREATE TABLE log_auditoria (
  id_log              INT         NOT NULL,
  id_usuario          INT         NULL,
  accion              VARCHAR(50) NOT NULL,
  entidad_afectada    VARCHAR(50) NOT NULL,
  id_entidad_afectada INT         NULL,
  fecha_hora          DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  detalle             TEXT        NULL,
  ip_origen           VARCHAR(45) NULL
) ENGINE=InnoDB;

CREATE TABLE configuracion_alarma (
  id_config                    INT         NOT NULL,
  nombre                       VARCHAR(50) NOT NULL,
  umbral_rechazos_consecutivos INT         NOT NULL,
  activa                       TINYINT(1)  NOT NULL DEFAULT 1,
  actualizado_por              INT         NULL
) ENGINE=InnoDB;
