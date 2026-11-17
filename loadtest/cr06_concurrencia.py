"""CR-06: envio concurrente de 20 carpetas del mismo batch (hilos simultaneos).

Esperado (plan de pruebas): un solo batch creado y 20 inspecciones, sin duplicados ni carreras.
Uso (API en marcha):  python loadtest/cr06_concurrencia.py
Variables: AZA_CAPTURE_API_KEY, AZA_LOAD_USER, AZA_LOAD_PASSWORD (y AZA_API_URL, por defecto http://127.0.0.1:8000)
Cada ejecucion usa un dia nuevo (lote nuevo), asi tambien se prueba la creacion simultanea del lote.
"""
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

URL = os.environ.get("AZA_API_URL", "http://127.0.0.1:8000")
API_KEY = os.environ.get("AZA_CAPTURE_API_KEY", "")
USUARIO = os.environ.get("AZA_LOAD_USER", "supervisor1")
CLAVE = os.environ.get("AZA_LOAD_PASSWORD", "")
HILOS = 20


def _pedir(metodo, ruta, cuerpo=None, cabeceras=None, formulario=None):
    datos, cab = None, dict(cabeceras or {})
    if cuerpo is not None:
        datos, cab["Content-Type"] = json.dumps(cuerpo).encode(), "application/json"
    if formulario is not None:
        datos = urllib.parse.urlencode(formulario).encode()
    req = urllib.request.Request(URL + ruta, data=datos, headers=cab, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None


def main() -> int:
    dia = datetime(2030, 1, 1) + timedelta(days=int(time.time()) % 3000)
    lote = f"L-{dia:%Y%m%d}"
    resultados = [None] * HILOS
    salida = threading.Barrier(HILOS)

    def enviar(i):
        momento = dia + timedelta(hours=10, seconds=i)
        cuerpo = {"nombre_carpeta": f"Trigger_{i + 1:04d}_{momento:%Y%m%d}_{momento:%H%M%S}",
                  "metricas": {"total_frames": 100, "exit_angle_deg": 45.0, "angle_confidence": 0.9},
                  "nombre_receta": "ALAMBRON-8"}
        salida.wait()  # todos los hilos disparan al mismo tiempo
        resultados[i] = _pedir("POST", "/inspecciones", cuerpo, {"X-API-Key": API_KEY})

    hilos = [threading.Thread(target=enviar, args=(i,)) for i in range(HILOS)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]

    codigos = [r[0] for r in resultados]
    creadas = sum(1 for r in resultados if r[0] == 201 and r[1] and r[1].get("creada"))
    estado, token = _pedir("POST", "/auth/login", formulario={"username": USUARIO, "password": CLAVE})
    if estado != 200:
        print(f"FALLO: no se pudo iniciar sesion para verificar (HTTP {estado})")
        return 1
    estado, lista = _pedir("GET", f"/inspecciones?codigo_lote={lote}&limit=100",
                           cabeceras={"Authorization": f"Bearer {token['access_token']}"})
    carpetas = {x["nombre_carpeta"] for x in lista or []}
    batches = {x["numero_batch"] for x in lista or []}
    print(f"Lote {lote}: respuestas HTTP {sorted(set(codigos))}; creadas={creadas}; "
          f"inspecciones en la base={len(lista or [])}; carpetas distintas={len(carpetas)}; batches={sorted(batches)}")
    ok = set(codigos) == {201} and creadas == HILOS and len(lista or []) == HILOS and len(carpetas) == HILOS and batches == {1}
    print("RESULTADO CR-06:", "APROBADO (un batch, 20 inspecciones, sin duplicados)" if ok else "FALLIDO")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
