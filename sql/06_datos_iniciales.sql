-- =====================================================================
-- 06_datos_iniciales.sql : catálogos mínimos (roles, recetas, alarma).
-- Los USUARIOS se crean con `python -m src.seed` (hash bcrypt + clave aleatoria);
-- no se insertan contraseñas desde SQL.
-- =====================================================================
USE aza_trefilado;

INSERT INTO roles (nombre_rol, descripcion) VALUES
 ('Operador',      'Operador de línea en turno: monitoreo y reconocimiento de alarmas'),
 ('Supervisor',    'Supervisor de producción: análisis, reportes y recetas del día'),
 ('Gerencia',      'Gerencia: KPIs, tendencias y exportación (solo lectura)'),
 ('Administrador', 'Administrador: usuarios, recetas, configuración y auditoría');

INSERT INTO recetas (nombre_receta, espesor_mm, materialidad, limite_min, limite_max, frame_util_inicio, frame_util_fin) VALUES
 ('ALAMBRON-5.5',  5.5, 'Acero al carbono', 0, 90, 10, 70),
 ('ALAMBRON-8',    8.0, 'Acero al carbono', 0, 90, 15, 80),
 ('ALAMBRON-16',  16.0, 'Acero al carbono', 0, 90, 20, 90);

INSERT INTO configuracion_alarma (nombre, umbral_rechazos_consecutivos) VALUES ('rechazos_consecutivos', 3);
