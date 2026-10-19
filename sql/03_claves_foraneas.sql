-- =====================================================================
-- 03_claves_foraneas.sql : relaciones (integridad referencial).
-- Jerarquía: lotes 1-N batches 1-N inspecciones ; inspecciones 1-N alarmas_eventos
-- =====================================================================
USE aza_trefilado;

ALTER TABLE usuarios        ADD CONSTRAINT fk_usuarios_rol      FOREIGN KEY (id_rol)        REFERENCES roles (id_rol);
ALTER TABLE lotes           ADD CONSTRAINT fk_lotes_receta      FOREIGN KEY (id_receta)     REFERENCES recetas (id_receta);
ALTER TABLE batches         ADD CONSTRAINT fk_batches_lote      FOREIGN KEY (id_lote)       REFERENCES lotes (id_lote) ON DELETE CASCADE;
ALTER TABLE inspecciones    ADD CONSTRAINT fk_insp_batch        FOREIGN KEY (id_batch)      REFERENCES batches (id_batch);
ALTER TABLE inspecciones    ADD CONSTRAINT fk_insp_operador     FOREIGN KEY (id_operador)   REFERENCES usuarios (id_usuario);
ALTER TABLE alarmas_eventos ADD CONSTRAINT fk_alarma_lote       FOREIGN KEY (id_lote)       REFERENCES lotes (id_lote);
ALTER TABLE alarmas_eventos ADD CONSTRAINT fk_alarma_batch      FOREIGN KEY (id_batch)      REFERENCES batches (id_batch);
ALTER TABLE alarmas_eventos ADD CONSTRAINT fk_alarma_insp       FOREIGN KEY (id_inspeccion) REFERENCES inspecciones (id_inspeccion);
ALTER TABLE alarmas_eventos ADD CONSTRAINT fk_alarma_operador   FOREIGN KEY (id_operador)   REFERENCES usuarios (id_usuario);
ALTER TABLE alarmas_eventos ADD CONSTRAINT fk_alarma_reconoce   FOREIGN KEY (reconocida_por) REFERENCES usuarios (id_usuario);
ALTER TABLE log_auditoria   ADD CONSTRAINT fk_log_usuario       FOREIGN KEY (id_usuario)    REFERENCES usuarios (id_usuario);
ALTER TABLE configuracion_alarma ADD CONSTRAINT fk_config_usuario FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario);
