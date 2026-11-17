-- =====================================================================
-- 09_verificacion_integridad.sql : controles de consistencia del modelo.
-- Cada consulta debe devolver 0 filas (o resultado = 0). Cubre las
-- redundancias controladas documentadas en el análisis de normalización.
-- =====================================================================
USE aza_trefilado;

-- V1. La alarma y su batch deben pertenecer al mismo lote (alarmas_eventos.id_lote es redundante a propósito).
SELECT a.id_alarma FROM alarmas_eventos a JOIN batches b ON b.id_batch = a.id_batch WHERE a.id_lote <> b.id_lote;

-- V2. La inspección de la alarma debe pertenecer al batch de la alarma.
SELECT a.id_alarma FROM alarmas_eventos a JOIN inspecciones i ON i.id_inspeccion = a.id_inspeccion
WHERE a.id_batch IS NOT NULL AND a.id_batch <> i.id_batch;

-- V3. Los límites del batch (fecha_inicio / fecha_fin) deben coincidir con su primera y última inspección.
SELECT b.id_batch FROM batches b JOIN (
   SELECT id_batch, MIN(fecha_hora) mn, MAX(fecha_hora) mx FROM inspecciones GROUP BY id_batch) x ON x.id_batch = b.id_batch
WHERE b.fecha_inicio <> x.mn OR b.fecha_fin <> x.mx;

-- V4. El día de cada inspección debe coincidir con el día de producción de su lote.
SELECT i.id_inspeccion FROM inspecciones i JOIN batches b ON b.id_batch = i.id_batch JOIN lotes l ON l.id_lote = b.id_lote
WHERE DATE(i.fecha_hora) <> l.fecha_produccion;

-- V5. El número y la fecha de cada inspección deben coincidir con su nombre de carpeta (clave natural).
SELECT id_inspeccion FROM inspecciones
WHERE nombre_carpeta NOT REGEXP '^Trigger_[0-9]{4,6}_[0-9]{8}_[0-9]{6}$'
   OR CAST(SUBSTRING_INDEX(SUBSTRING_INDEX(nombre_carpeta,'_',2),'_',-1) AS UNSIGNED) <> numero_trigger
   OR DATE_FORMAT(fecha_hora,'%Y%m%d_%H%i%S') <> SUBSTRING(nombre_carpeta, LENGTH(nombre_carpeta)-14);

-- V6. El estado debe ser coherente con la receta del lote (solo si la receta no cambió desde la inspección).
SELECT i.id_inspeccion FROM inspecciones i JOIN batches b ON b.id_batch = i.id_batch JOIN lotes l ON l.id_lote = b.id_lote
LEFT JOIN recetas r ON r.id_receta = l.id_receta
WHERE (r.id_receta IS NULL AND i.estado <> 'SIN RECETA')
   OR (r.id_receta IS NOT NULL AND i.estado = 'SIN RECETA')
   OR (r.id_receta IS NOT NULL AND i.estado = 'APROBADO'  AND NOT (i.angulo BETWEEN r.limite_min AND r.limite_max))
   OR (r.id_receta IS NOT NULL AND i.estado = 'RECHAZADO' AND     (i.angulo BETWEEN r.limite_min AND r.limite_max));

-- V7. El JSON crudo debe repetir el mismo ángulo que la columna escalar.
SELECT id_inspeccion FROM inspecciones
WHERE metricas_json IS NOT NULL AND ABS(CAST(JSON_VALUE(metricas_json,'$.exit_angle_deg') AS DOUBLE) - angulo) > 0.0001;

-- V8. Huérfanos lógicos: la ruta de evidencia debe empezar con el día de la inspección.
SELECT id_inspeccion FROM inspecciones
WHERE ruta_evidencia IS NOT NULL AND ruta_evidencia NOT LIKE CONCAT(DATE_FORMAT(fecha_hora,'%Y%m%d'), '/%');
