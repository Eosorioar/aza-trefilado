-- =====================================================================
-- 05_eliminar_tablas.sql : elimina las tablas (ejecutar DESPUÉS del 04).
-- ¡DESTRUCTIVO! Solo para reinstalar el esquema en desarrollo/pruebas.
-- =====================================================================
USE aza_trefilado;

DROP TABLE IF EXISTS configuracion_alarma;
DROP TABLE IF EXISTS log_auditoria;
DROP TABLE IF EXISTS alarmas_eventos;
DROP TABLE IF EXISTS inspecciones;
DROP TABLE IF EXISTS batches;
DROP TABLE IF EXISTS lotes;
DROP TABLE IF EXISTS recetas;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS roles;
