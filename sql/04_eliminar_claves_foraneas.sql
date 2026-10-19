-- =====================================================================
-- 04_eliminar_claves_foraneas.sql : elimina TODAS las FK (reversa del 03).
-- Necesario antes de borrar tablas en cualquier orden.
-- =====================================================================
USE aza_trefilado;

ALTER TABLE configuracion_alarma DROP FOREIGN KEY fk_config_usuario;
ALTER TABLE log_auditoria        DROP FOREIGN KEY fk_log_usuario;
ALTER TABLE alarmas_eventos      DROP FOREIGN KEY fk_alarma_reconoce;
ALTER TABLE alarmas_eventos      DROP FOREIGN KEY fk_alarma_operador;
ALTER TABLE alarmas_eventos      DROP FOREIGN KEY fk_alarma_insp;
ALTER TABLE alarmas_eventos      DROP FOREIGN KEY fk_alarma_batch;
ALTER TABLE alarmas_eventos      DROP FOREIGN KEY fk_alarma_lote;
ALTER TABLE inspecciones         DROP FOREIGN KEY fk_insp_operador;
ALTER TABLE inspecciones         DROP FOREIGN KEY fk_insp_batch;
ALTER TABLE batches              DROP FOREIGN KEY fk_batches_lote;
ALTER TABLE lotes                DROP FOREIGN KEY fk_lotes_receta;
ALTER TABLE usuarios             DROP FOREIGN KEY fk_usuarios_rol;
