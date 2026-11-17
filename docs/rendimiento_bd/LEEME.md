# Mediciones de rendimiento de la base de datos (ES3)

Evidencia de `docs/Modelo_de_datos_ES3_AZA` (secciones 5 a 8).

- `gen_volumen.sql`: genera ~1.000.000 de inspecciones sintéticas (730 lotes, 2.920 batches, ~4.500 alarmas, 300.000 eventos de auditoría). **Solo para medir; nunca en producción.**
- `bench.py`: ejecuta `ANALYZE` de cada consulta, 7 repeticiones, y guarda tiempo y filas leídas. `writetest.py`: costo de escritura. `plans.py`: planes EXPLAIN.
- `orm_queries.json`: SQL real que genera SQLAlchemy (versión actual y propuesta).
- `res_antes_final.json` / `res_despues_final.json`, `write_*.json`, `plans_*.json`: resultados (MariaDB 10.11, 1 GB de buffer).

Los programas usan una ruta de socket del equipo donde se midió (`/home/claude/work/db/run/m.sock`); para repetirlos, cambiar la conexión de `pymysql` por la de su MariaDB.
