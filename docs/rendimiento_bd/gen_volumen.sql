-- Generador de volumen sintético (SOLO PARA MEDICIÓN; no usar en producción).
-- ~2 años de producción: 730 lotes, 2.920 batches, ~1.000.000 inspecciones.
USE aza_trefilado;
SET @@session.sql_mode = '';
SET autocommit = 0; SET unique_checks = 0; SET foreign_key_checks = 0;

-- Usuarios sintéticos (el hash NO es una contraseña real)
INSERT INTO usuarios (username, password_hash, id_rol, activo)
SELECT CONCAT('usr_', seq), 'x-hash-sintetico-no-valido', 1 + (seq MOD 4), 1 FROM seq_1_to_12;
-- Alias para usar seq con columna 'n'
COMMIT;

-- Lotes (1 por día)
INSERT INTO lotes (codigo_lote, fecha_produccion, id_receta, estado_lote, fecha_creacion)
SELECT CONCAT('L-', DATE_FORMAT(d, '%Y%m%d')), d, 1 + (DAYOFYEAR(d) MOD 3), 'CERRADO', d
FROM (SELECT DATE_ADD('2024-11-13', INTERVAL (seq-1) DAY) AS d FROM seq_1_to_730) x;
COMMIT;

-- Batches (4 por lote)
INSERT INTO batches (id_lote, numero_batch, fecha_inicio, fecha_fin)
SELECT l.id_lote, k.seq, TIMESTAMP(l.fecha_produccion, '06:00:00') + INTERVAL ((k.seq-1)*3) HOUR,
       TIMESTAMP(l.fecha_produccion, '06:00:00') + INTERVAL ((k.seq-1)*3) HOUR + INTERVAL 7140 SECOND
FROM lotes l JOIN seq_1_to_4 k;
COMMIT;

-- Inspecciones (340 por batch ≈ 1 barra cada 21 s)
INSERT INTO inspecciones (id_batch, id_operador, nombre_carpeta, numero_trigger, fecha_hora, angulo,
                          confianza_angulo, confianza_salida, total_frames, estado, observacion, metricas_json, ruta_evidencia)
SELECT id_batch, 1 + (n MOD 12),
       CONCAT('Trigger_', LPAD(id_batch*1000 + n, 6, '0'), '_', DATE_FORMAT(f, '%Y%m%d_%H%i%S')),
       n, f, ang, 0.80 + RAND()*0.2, 0.80 + RAND()*0.2, 60 + FLOOR(RAND()*40),
       CASE WHEN r < 0.02 THEN 'SIN RECETA' WHEN ang > 90 THEN 'RECHAZADO' ELSE 'APROBADO' END,
       NULL,
       JSON_OBJECT('total_frames', 80, 'scene', 'trefilado', 'mean_background', 12.5, 'first_exit_frame', 21,
                   'exit_confidence', 0.93, 'circle_cx', 320.4, 'circle_cy', 241.7, 'circle_radius', 118.2,
                   'circle_method', 'hough', 'circle_support_frames', 14, 'angle_frame', 38,
                   'exit_angle_deg', ang, 'angle_confidence', 0.91, 'diagnostic_path', 'diag/frame_038.png'),
       CONCAT(DATE_FORMAT(f, '%Y%m%d'), '/Trigger_', LPAD(id_batch*1000 + n, 6, '0'))
FROM (SELECT b.id_batch, s.seq AS n, b.fecha_inicio + INTERVAL (s.seq*21) SECOND AS f,
             ROUND(POW(RAND(), 0.55)*95, 3) AS ang, RAND() AS r
      FROM batches b JOIN seq_1_to_340 s) t;
COMMIT;

-- Alarmas: ~0,4 % de las inspecciones rechazadas; 5 % pendientes
INSERT INTO alarmas_eventos (id_lote, id_batch, id_inspeccion, tipo_alarma, descripcion, angulo, id_operador, fecha_hora,
                             reconocida_por, fecha_reconocimiento, comentario)
SELECT b.id_lote, i.id_batch, i.id_inspeccion, 'RECHAZOS_CONSECUTIVOS', 'Alarma sintética de prueba', i.angulo, i.id_operador, i.fecha_hora,
       IF(RAND() < 0.05, NULL, 1 + (i.id_inspeccion MOD 12)),
       NULL, NULL
FROM inspecciones i JOIN batches b ON b.id_batch = i.id_batch
WHERE i.estado = 'RECHAZADO' AND RAND() < 0.05;
UPDATE alarmas_eventos SET fecha_reconocimiento = fecha_hora + INTERVAL 4 MINUTE WHERE reconocida_por IS NOT NULL;
COMMIT;

-- Auditoría: 300.000 eventos
INSERT INTO log_auditoria (id_usuario, accion, entidad_afectada, id_entidad_afectada, fecha_hora, detalle, ip_origen)
SELECT 1 + (n MOD 12),
       ELT(1 + (n MOD 10), 'login_ok','login_ok','login_ok','login_ok','login_ok','login_ok','login_fallido','exportar','reconocer_alarma','editar'),
       ELT(1 + (n MOD 4), 'usuario','alarma','inspeccion','receta'), n MOD 5000,
       TIMESTAMP('2024-11-13') + INTERVAL FLOOR(RAND()*63072000) SECOND, 'evento sintético', '172.18.0.1'
FROM (SELECT seq AS n FROM seq_1_to_300000) z;
COMMIT;
SET unique_checks = 1; SET foreign_key_checks = 1;
ANALYZE TABLE roles, usuarios, recetas, lotes, batches, inspecciones, alarmas_eventos, log_auditoria, configuracion_alarma;
