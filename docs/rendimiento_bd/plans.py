import pymysql, json, sys
c=pymysql.connect(unix_socket='/home/claude/work/db/run/m.sock',user='root',database='aza_trefilado',autocommit=True);cur=c.cursor()
orm=json.load(open('orm_queries.json'))
Q={
"Q06":"SELECT DATE(i.fecha_hora) f, AVG(i.angulo) FROM inspecciones i WHERE i.fecha_hora>='2026-08-14 00:00:00' AND i.fecha_hora<='2026-11-12 23:59:59' GROUP BY DATE(i.fecha_hora) ORDER BY DATE(i.fecha_hora)",
"Q10":"SELECT * FROM log_auditoria WHERE id_usuario=5 ORDER BY fecha_hora DESC, id_log DESC LIMIT 200",
"H4a":orm['actual']['H4 Historial ORM: sin filtros (primera página)'],
"H4p":orm['propuesta']['H4 Historial ORM: sin filtros (primera página)'],
}
out={}
for k,q in Q.items():
    cur.execute("EXPLAIN "+q); cols=[d[0] for d in cur.description]
    out[k]=[{c_:(str(v) if v is not None else "NULL") for c_,v in zip(cols,r) if c_ in ("table","type","key","rows","Extra")} for r in cur.fetchall()]
json.dump(out,open(f'plans_{sys.argv[1]}.json','w'),ensure_ascii=False,indent=1)
for k,v in out.items(): print(k,[ (x['table'],x['type'],x['key'],x['rows']) for x in v][:3])
