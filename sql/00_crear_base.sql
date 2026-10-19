-- =====================================================================
-- AZA - Monitoreo y Trazabilidad del Trefilado  |  MariaDB 10.x
-- 00_crear_base.sql : crea la base de datos y el usuario de aplicación
-- Ejecutar como administrador (root) en HeidiSQL o con el cliente mariadb.
-- IMPORTANTE: cambie la contraseña de 'aza_app' antes de ejecutar.
-- =====================================================================
CREATE DATABASE IF NOT EXISTS aza_trefilado
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Principio de mínimo privilegio: la aplicación NO usa root ni puede borrar la BD.
CREATE USER IF NOT EXISTS 'aza_app'@'localhost' IDENTIFIED BY 'CAMBIAR_ESTA_CLAVE';
GRANT SELECT, INSERT, UPDATE, DELETE ON aza_trefilado.* TO 'aza_app'@'localhost';
FLUSH PRIVILEGES;
