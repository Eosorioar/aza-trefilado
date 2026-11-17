-- =====================================================================
-- 08b_revertir_optimizacion.sql : deja el esquema como estaba al terminar ES2.
-- Idempotente (puede ejecutarse más de una vez).
-- =====================================================================
USE aza_trefilado;

ALTER TABLE lotes                DROP CONSTRAINT IF EXISTS ck_lote_codigo;
ALTER TABLE usuarios             DROP CONSTRAINT IF EXISTS ck_usuarios_intentos;
ALTER TABLE configuracion_alarma DROP CONSTRAINT IF EXISTS ck_config_umbral;
ALTER TABLE alarmas_eventos      DROP CONSTRAINT IF EXISTS ck_alarma_reconocimiento;
ALTER TABLE inspecciones         DROP CONSTRAINT IF EXISTS ck_insp_frames;
ALTER TABLE inspecciones         DROP CONSTRAINT IF EXISTS ck_insp_confianza;

-- La FK necesita un índice que empiece por id_usuario: se recrea el propio antes de borrar el compuesto.
CREATE INDEX IF NOT EXISTS fk_log_usuario ON log_auditoria (id_usuario);
DROP INDEX IF EXISTS ix_log_accion_fecha  ON log_auditoria;
DROP INDEX IF EXISTS ix_log_usuario_fecha ON log_auditoria;

DROP INDEX IF EXISTS ix_insp_cobertura    ON inspecciones;
CREATE INDEX IF NOT EXISTS ix_insp_estado ON inspecciones (estado);
DROP INDEX IF EXISTS ix_insp_estado_fecha ON inspecciones;
