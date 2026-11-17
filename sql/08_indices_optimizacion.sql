-- =====================================================================
-- 08_indices_optimizacion.sql : optimización del esquema (Entrega 3, I3.3)
-- Ejecutar DESPUÉS de 01, 02 y 03. Es idempotente (puede ejecutarse más de una vez);
-- para revertir use 08b_revertir_optimizacion.sql.
-- Cada cambio fue medido con EXPLAIN/ANALYZE sobre ~1.000.000 de inspecciones
-- (ver documento Modelo_de_datos_ES3, sección 7).
-- =====================================================================
USE aza_trefilado;

-- ---------------------------------------------------------------------
-- A. inspecciones
-- ---------------------------------------------------------------------
-- A1. Filtro por estado + orden cronológico (Historial de rechazos, UC-06/UC-09).
--     "estado" tiene solo 3 valores, así que un índice solo por estado casi no
--     selecciona; con la fecha como segunda columna sirve filtro y ORDER BY.
CREATE INDEX IF NOT EXISTS ix_insp_estado_fecha ON inspecciones (estado, fecha_hora);
DROP INDEX IF EXISTS ix_insp_estado ON inspecciones;      -- queda cubierto por el prefijo de A1

-- A2. Índice de cobertura para el dashboard (UC-13/UC-14): totales por estado y
--     ángulo promedio diario se resuelven leyendo solo el índice (sin tocar la tabla).
--     Se MANTIENE ix_insp_fecha (fecha_hora, id) porque el orden "fecha DESC, id DESC"
--     del monitor y del historial depende de que el id siga inmediatamente a la fecha.
CREATE INDEX IF NOT EXISTS ix_insp_cobertura ON inspecciones (fecha_hora, estado, angulo);

-- ---------------------------------------------------------------------
-- B. log_auditoria (crece sin límite; se consulta por usuario, acción y fecha)
-- ---------------------------------------------------------------------
-- B1/B2. La FK fk_log_usuario sigue protegida: InnoDB la apoya en el prefijo id_usuario del nuevo índice,
--        por lo que el índice propio de la FK queda redundante y se elimina.
CREATE INDEX IF NOT EXISTS ix_log_usuario_fecha ON log_auditoria (id_usuario, fecha_hora);
CREATE INDEX IF NOT EXISTS ix_log_accion_fecha  ON log_auditoria (accion, fecha_hora);
DROP INDEX IF EXISTS fk_log_usuario ON log_auditoria;   -- redundante: lo cubre ix_log_usuario_fecha

-- ---------------------------------------------------------------------
-- C. Reglas de integridad adicionales (dominio y reglas de negocio)
--    Todas ya se validan en la API (Pydantic); aquí se refuerzan en la base de
--    datos para que ningún cliente SQL ni script futuro pueda saltárselas.
-- ---------------------------------------------------------------------
ALTER TABLE inspecciones ADD CONSTRAINT IF NOT EXISTS ck_insp_confianza
  CHECK ((confianza_angulo IS NULL OR confianza_angulo BETWEEN 0 AND 1)
     AND (confianza_salida IS NULL OR confianza_salida BETWEEN 0 AND 1));
ALTER TABLE inspecciones ADD CONSTRAINT IF NOT EXISTS ck_insp_frames
  CHECK (total_frames IS NULL OR total_frames >= 0);
ALTER TABLE alarmas_eventos ADD CONSTRAINT IF NOT EXISTS ck_alarma_reconocimiento
  CHECK ((reconocida_por IS NULL) = (fecha_reconocimiento IS NULL));   -- quién y cuándo, siempre juntos
ALTER TABLE configuracion_alarma ADD CONSTRAINT IF NOT EXISTS ck_config_umbral
  CHECK (umbral_rechazos_consecutivos BETWEEN 1 AND 100);
ALTER TABLE usuarios ADD CONSTRAINT IF NOT EXISTS ck_usuarios_intentos
  CHECK (intentos_fallidos >= 0);
ALTER TABLE lotes ADD CONSTRAINT IF NOT EXISTS ck_lote_codigo
  CHECK (codigo_lote = CONCAT('L-', REPLACE(CAST(fecha_produccion AS CHAR), '-', '')));  -- código derivado de la fecha

ANALYZE TABLE inspecciones, log_auditoria, alarmas_eventos, lotes, usuarios, configuracion_alarma;
