-- =====================================================================
-- 07_consultas_trazabilidad.sql : consultas de ejemplo para la demostración.
-- =====================================================================
USE aza_trefilado;

-- Trazabilidad completa Lote -> Batch -> Inspección
SELECT l.codigo_lote, r.nombre_receta, b.numero_batch, i.nombre_carpeta, i.angulo, i.estado
FROM lotes l
JOIN batches b       ON b.id_lote = l.id_lote
JOIN inspecciones i  ON i.id_batch = b.id_batch
LEFT JOIN recetas r  ON r.id_receta = l.id_receta
ORDER BY l.fecha_produccion, b.numero_batch, i.fecha_hora;

-- Tasa de aprobación por lote
SELECT l.codigo_lote, COUNT(*) AS total,
       ROUND(100 * SUM(i.estado = 'APROBADO') / COUNT(*), 1) AS pct_aprobacion
FROM lotes l JOIN batches b ON b.id_lote = l.id_lote JOIN inspecciones i ON i.id_batch = b.id_batch
GROUP BY l.codigo_lote;

-- Alarmas pendientes con su contexto
SELECT a.id_alarma, l.codigo_lote, b.numero_batch, a.angulo, a.fecha_hora
FROM alarmas_eventos a
JOIN lotes l ON l.id_lote = a.id_lote
LEFT JOIN batches b ON b.id_batch = a.id_batch
WHERE a.reconocida_por IS NULL ORDER BY a.fecha_hora DESC;

-- Dato no estructurado: campo dentro del JSON crudo de la captura
SELECT nombre_carpeta, JSON_VALUE(metricas_json, '$.exit_angle_deg') AS angulo_json,
       JSON_VALUE(metricas_json, '$.circle_method') AS metodo_circulo
FROM inspecciones LIMIT 10;
