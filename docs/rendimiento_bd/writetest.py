import pymysql, time, sys, statistics, json
c = pymysql.connect(unix_socket='/home/claude/work/db/run/m.sock', user='root', database='aza_trefilado', autocommit=False)
cur = c.cursor()
res = []
for rep in range(5):
    t = time.perf_counter()
    for k in range(2000):
        cur.execute("INSERT INTO inspecciones (id_batch,id_operador,nombre_carpeta,numero_trigger,fecha_hora,angulo,confianza_angulo,confianza_salida,total_frames,estado,metricas_json,ruta_evidencia) VALUES (%s,1,%s,%s,NOW(),45.5,0.9,0.9,80,'APROBADO','{\"a\":1}','x')", (100 + k % 50, f"Trigger_W{rep}_{k:06d}", k))
        c.commit()
    res.append((time.perf_counter() - t) / 2000 * 1000)
    cur.execute("DELETE FROM inspecciones WHERE nombre_carpeta LIKE 'Trigger_W%'"); c.commit()
print(json.dumps({"ms_por_insercion_mediana": round(statistics.median(res), 3)}))
json.dump({"ms_por_insercion_mediana": round(statistics.median(res), 3), "todas": [round(x,3) for x in res]}, open(f'/home/claude/work/db/write_{sys.argv[1]}.json', 'w'))
