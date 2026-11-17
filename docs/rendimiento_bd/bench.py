import pymysql, json, sys, time, statistics
stage = sys.argv[1]
c = pymysql.connect(unix_socket='/home/claude/work/db/run/m.sock', user='root', database='aza_trefilado', autocommit=True)
cur = c.cursor()
cur.execute("SET GLOBAL innodb_buffer_pool_size=1073741824")
D30 = ("2026-10-13 00:00:00", "2026-11-12 23:59:59")
D7 = ("2026-11-06 00:00:00", "2026-11-12 23:59:59")
D90 = ("2026-08-14 00:00:00", "2026-11-12 23:59:59")
JOIN = "FROM inspecciones i JOIN batches b ON b.id_batch=i.id_batch JOIN lotes l ON l.id_lote=b.id_lote"
Q = {
 "Q01 Monitor: última inspección": ("SELECT i.* FROM inspecciones i ORDER BY i.fecha_hora DESC, i.id_inspeccion DESC LIMIT 1", ()),
 "Q02 Historial: rango 7 d + estado": (f"SELECT i.id_inspeccion,i.fecha_hora,i.angulo,i.estado,b.numero_batch,l.codigo_lote {JOIN} WHERE i.fecha_hora>=%s AND i.fecha_hora<=%s AND i.estado=%s ORDER BY i.fecha_hora DESC, i.id_inspeccion DESC LIMIT 50", (*D7, "RECHAZADO")),
 "Q03 Historial: solo estado (sin fechas)": (f"SELECT i.id_inspeccion,i.fecha_hora,i.angulo,i.estado,b.numero_batch,l.codigo_lote {JOIN} WHERE i.estado=%s ORDER BY i.fecha_hora DESC, i.id_inspeccion DESC LIMIT 50", ("RECHAZADO",)),
 "Q04 Historial: por código de lote": (f"SELECT i.id_inspeccion,i.fecha_hora,i.angulo,i.estado,b.numero_batch,l.codigo_lote {JOIN} WHERE l.codigo_lote=%s ORDER BY i.fecha_hora DESC, i.id_inspeccion DESC LIMIT 50", ("L-20260901",)),
 "Q05 Dashboard: totales por estado (30 d)": ("SELECT i.estado, COUNT(i.id_inspeccion) FROM inspecciones i WHERE i.fecha_hora>=%s AND i.fecha_hora<=%s GROUP BY i.estado", D30),
 "Q06 Dashboard: ángulo promedio diario (90 d)": ("SELECT DATE(i.fecha_hora) f, AVG(i.angulo) FROM inspecciones i WHERE i.fecha_hora>=%s AND i.fecha_hora<=%s GROUP BY DATE(i.fecha_hora) ORDER BY DATE(i.fecha_hora)", D90),
 "Q07 Dashboard: producción por receta (30 d)": ("SELECT r.nombre_receta, COUNT(i.id_inspeccion) FROM inspecciones i JOIN batches b ON b.id_batch=i.id_batch JOIN lotes l ON l.id_lote=b.id_lote JOIN recetas r ON l.id_receta=r.id_receta WHERE i.fecha_hora>=%s AND i.fecha_hora<=%s GROUP BY r.nombre_receta", D30),
 "Q08 Alarmas: listado de pendientes": ("SELECT a.*, l.codigo_lote FROM alarmas_eventos a JOIN lotes l ON l.id_lote=a.id_lote WHERE a.reconocida_por IS NULL ORDER BY a.fecha_hora DESC, a.id_alarma DESC", ()),
 "Q09 Alarmas: contador de pendientes": ("SELECT COUNT(*) FROM alarmas_eventos a WHERE a.reconocida_por IS NULL", ()),
 "Q10 Auditoría: por usuario": ("SELECT * FROM log_auditoria WHERE id_usuario=%s ORDER BY fecha_hora DESC, id_log DESC LIMIT 200", (5,)),
 "Q11 Auditoría: acción + rango 30 d": ("SELECT * FROM log_auditoria WHERE accion=%s AND fecha_hora>=%s AND fecha_hora<=%s ORDER BY fecha_hora DESC, id_log DESC LIMIT 200", ("login_fallido", *D30)),
 "Q12 Ingesta: idempotencia por carpeta": ("SELECT * FROM inspecciones WHERE nombre_carpeta=%s", ("Trigger_180200_20260206_090145",)),
 "Q13 Ingesta: racha de rechazos del batch": ("SELECT estado FROM inspecciones WHERE id_batch=%s ORDER BY fecha_hora DESC, id_inspeccion DESC LIMIT 4", (2500,)),
 "Q14 Exportación CSV de un lote": (f"SELECT i.id_inspeccion,i.fecha_hora,l.codigo_lote,b.numero_batch,i.nombre_carpeta,i.angulo,i.estado {JOIN} WHERE l.codigo_lote=%s ORDER BY i.fecha_hora DESC", ("L-20260901",)),
}
import os
orm = json.load(open('/home/claude/work/db/orm_queries.json'))
for k, v in orm['actual'].items(): Q[k + ' [actual]'] = (v.replace('%', '%%'), ())
if os.environ.get('CON_PROPUESTA'):
    for k, v in orm['propuesta'].items():
        if k.startswith('H0'): continue
        Q[k + ' [propuesta]'] = (v.replace('%', '%%'), ())
# las consultas manuales Q02-Q04 quedan reemplazadas por las del ORM
for k in [k for k in Q if k.startswith(('Q02', 'Q03', 'Q04', 'Q01'))]: del Q[k]
out = {}
for name, (sql, params) in Q.items():
    cur.execute("ANALYZE " + sql, params or None)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    plan = [dict(zip(cols, r)) for r in rows]
    r_rows = sum(int(float(p["r_rows"])) for p in plan if p.get("r_rows") is not None)
    keys = [f'{p["table"]}:{p["key"]}' for p in plan]
    extra = [str(p["Extra"]) for p in plan]
    cur.execute(sql, params or None); cur.fetchall()  # warm-up
    ts = []
    for _ in range(7):
        t = time.perf_counter(); cur.execute(sql, params or None); cur.fetchall(); ts.append((time.perf_counter() - t) * 1000)
    out[name] = {"ms": round(statistics.median(ts), 2), "filas_leidas": r_rows, "indices": keys, "extra": extra, "tipo": [p["type"] for p in plan]}
    print(f'{name[:60]:60s} {out[name]["ms"]:9.2f} ms  filas={r_rows:8d}  {keys}  {extra}')
json.dump(out, open(f'/home/claude/work/db/res_{stage}.json', 'w'), ensure_ascii=False, indent=1)
