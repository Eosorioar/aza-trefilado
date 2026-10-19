-- =====================================================================
-- 02_claves_primarias.sql : PK, AUTO_INCREMENT, UNIQUE, CHECK e índices.
-- =====================================================================
USE aza_trefilado;

-- Llaves primarias
ALTER TABLE roles                ADD CONSTRAINT pk_roles                PRIMARY KEY (id_rol);
ALTER TABLE usuarios             ADD CONSTRAINT pk_usuarios             PRIMARY KEY (id_usuario);
ALTER TABLE recetas              ADD CONSTRAINT pk_recetas              PRIMARY KEY (id_receta);
ALTER TABLE lotes                ADD CONSTRAINT pk_lotes                PRIMARY KEY (id_lote);
ALTER TABLE batches              ADD CONSTRAINT pk_batches              PRIMARY KEY (id_batch);
ALTER TABLE inspecciones         ADD CONSTRAINT pk_inspecciones         PRIMARY KEY (id_inspeccion);
ALTER TABLE alarmas_eventos      ADD CONSTRAINT pk_alarmas_eventos      PRIMARY KEY (id_alarma);
ALTER TABLE log_auditoria        ADD CONSTRAINT pk_log_auditoria        PRIMARY KEY (id_log);
ALTER TABLE configuracion_alarma ADD CONSTRAINT pk_configuracion_alarma PRIMARY KEY (id_config);

-- Autoincremento (requiere que la columna ya sea clave)
ALTER TABLE roles                MODIFY id_rol        INT NOT NULL AUTO_INCREMENT;
ALTER TABLE usuarios             MODIFY id_usuario    INT NOT NULL AUTO_INCREMENT;
ALTER TABLE recetas              MODIFY id_receta     INT NOT NULL AUTO_INCREMENT;
ALTER TABLE lotes                MODIFY id_lote       INT NOT NULL AUTO_INCREMENT;
ALTER TABLE batches              MODIFY id_batch      INT NOT NULL AUTO_INCREMENT;
ALTER TABLE inspecciones         MODIFY id_inspeccion INT NOT NULL AUTO_INCREMENT;
ALTER TABLE alarmas_eventos      MODIFY id_alarma     INT NOT NULL AUTO_INCREMENT;
ALTER TABLE log_auditoria        MODIFY id_log        INT NOT NULL AUTO_INCREMENT;
ALTER TABLE configuracion_alarma MODIFY id_config     INT NOT NULL AUTO_INCREMENT;

-- Unicidad (claves candidatas / reglas de negocio)
ALTER TABLE roles                ADD CONSTRAINT uq_roles_nombre      UNIQUE (nombre_rol);
ALTER TABLE usuarios             ADD CONSTRAINT uq_usuarios_username UNIQUE (username);
ALTER TABLE recetas              ADD CONSTRAINT uq_recetas_nombre    UNIQUE (nombre_receta);
ALTER TABLE lotes                ADD CONSTRAINT uq_lotes_codigo      UNIQUE (codigo_lote);
ALTER TABLE lotes                ADD CONSTRAINT uq_lotes_fecha       UNIQUE (fecha_produccion);   -- 1 lote por día
ALTER TABLE batches              ADD CONSTRAINT uq_lote_numero_batch UNIQUE (id_lote, numero_batch);
ALTER TABLE inspecciones         ADD CONSTRAINT uq_insp_carpeta      UNIQUE (nombre_carpeta);     -- idempotencia
ALTER TABLE configuracion_alarma ADD CONSTRAINT uq_config_nombre     UNIQUE (nombre);

-- Integridad de dominio
ALTER TABLE recetas      ADD CONSTRAINT ck_recetas_limites CHECK (limite_min < limite_max AND espesor_mm > 0);
ALTER TABLE inspecciones ADD CONSTRAINT ck_insp_estado     CHECK (estado IN ('APROBADO','RECHAZADO','SIN RECETA'));
ALTER TABLE inspecciones ADD CONSTRAINT ck_insp_angulo     CHECK (angulo >= 0 AND angulo < 360);
ALTER TABLE inspecciones ADD CONSTRAINT ck_insp_json       CHECK (metricas_json IS NULL OR JSON_VALID(metricas_json));
ALTER TABLE batches      ADD CONSTRAINT ck_batch_fechas    CHECK (fecha_fin >= fecha_inicio);

-- Índices de consulta (dashboard, filtros e histórico)
CREATE INDEX ix_insp_fecha   ON inspecciones (fecha_hora);
CREATE INDEX ix_insp_estado  ON inspecciones (estado);
CREATE INDEX ix_insp_batch   ON inspecciones (id_batch, fecha_hora);
CREATE INDEX ix_alarma_fecha ON alarmas_eventos (fecha_hora);
CREATE INDEX ix_log_fecha    ON log_auditoria (fecha_hora);
