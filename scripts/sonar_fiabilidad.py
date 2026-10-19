"""Resume los problemas de FIABILIDAD (Reliability) de SonarQube por regla y archivo.
Uso (cmd):  set SONAR_TOKEN=<token temporal>  &  python sonar_fiabilidad.py
No imprime el token. Genera fiabilidad_sonar.csv y muestra el resumen en pantalla."""
import base64, csv, json, os, urllib.request, urllib.parse, collections
HOST = os.environ.get("SONAR_HOST", "http://localhost:9000")
TOKEN = os.environ["SONAR_TOKEN"]
KEY = os.environ.get("SONAR_PROJECT", "aza-trefilado")
auth = "Basic " + base64.b64encode((TOKEN + ":").encode()).decode()

def get(path, **p):
    req = urllib.request.Request(f"{HOST}{path}?{urllib.parse.urlencode(p)}", headers={"Authorization": auth})
    return json.load(urllib.request.urlopen(req))

filas, page = [], 1
while True:
    d = get("/api/issues/search", componentKeys=KEY, impactSoftwareQualities="RELIABILITY",
            resolved="false", ps=500, p=page)
    for i in d["issues"]:
        imp = next((x["severity"] for x in i.get("impacts", []) if x["softwareQuality"] == "RELIABILITY"), "")
        filas.append([i["rule"], imp, i["component"].split(":", 1)[-1], i.get("line", ""), i["message"], i["status"]])
    if page * 500 >= d["paging"]["total"]:
        break
    page += 1

with open("fiabilidad_sonar.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["regla", "severidad", "archivo", "linea", "mensaje", "estado"]); w.writerows(filas)

print(f"TOTAL fiabilidad abiertos: {len(filas)}\n")
for k, v in collections.Counter((r[0], r[1]) for r in filas).most_common():
    print(f"{v:3d}  {k[0]}  [{k[1]}]")
print()
for k, v in collections.Counter(r[2] for r in filas).most_common(15):
    print(f"{v:3d}  {k}")
