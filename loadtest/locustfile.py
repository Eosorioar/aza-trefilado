"""Pruebas de carga / estrés / volumen con Locust.

Perfiles de usuario simulados:
  * SupervisorWeb : consulta dashboard, historial paginado y trazabilidad (lectura).
  * CapturaMaquina: envía inspecciones (escritura, idempotente) con la API key.

Ejecución (ver docs/INSTRUCCIONES_PRUEBAS.md):
  locust -f loadtest/locustfile.py --host http://127.0.0.1:8000 --headless -u 50 -r 5 -t 2m --csv resultados/carga
Variables: AZA_LOAD_USER, AZA_LOAD_PASSWORD, AZA_CAPTURE_API_KEY
"""
import itertools
import os
import random
import time
from datetime import datetime, timedelta

from locust import HttpUser, between, task

USUARIO = os.environ.get("AZA_LOAD_USER", "supervisor1")
CLAVE = os.environ.get("AZA_LOAD_PASSWORD", "")
API_KEY = os.environ.get("AZA_CAPTURE_API_KEY", "")
_contador = itertools.count(int(time.time()) % 1_000_000)


class SupervisorWeb(HttpUser):
    weight = 4
    wait_time = between(1, 3)

    def on_start(self):
        r = self.client.post("/auth/login", data={"username": USUARIO, "password": CLAVE}, name="POST /auth/login")
        self.headers = {"Authorization": f"Bearer {r.json().get('access_token', '')}"} if r.status_code == 200 else {}

    @task(3)
    def dashboard(self):
        self.client.get("/reportes/dashboard", headers=self.headers, name="GET /reportes/dashboard")

    @task(5)
    def historial(self):
        self.client.get(f"/inspecciones?limit=20&offset={random.randint(0, 200)}", headers=self.headers, name="GET /inspecciones")

    @task(2)
    def ultima(self):
        self.client.get("/inspecciones/ultima", headers=self.headers, name="GET /inspecciones/ultima")

    @task(1)
    def trazabilidad(self):
        self.client.get("/lotes/1/trazabilidad", headers=self.headers, name="GET /lotes/{id}/trazabilidad")


class CapturaMaquina(HttpUser):
    weight = 1
    wait_time = between(0.2, 1)

    @task
    def enviar_inspeccion(self):
        n = next(_contador) % 9999 + 1
        momento = datetime.now() - timedelta(seconds=random.randint(0, 3600))
        cuerpo = {
            "nombre_carpeta": f"Trigger_{n:04d}_{momento:%Y%m%d}_{momento:%H%M%S}",
            "metricas": {"total_frames": 100, "exit_angle_deg": round(random.uniform(20, 115), 2), "angle_confidence": 0.9},
            "nombre_receta": "ALAMBRON-8",
        }
        self.client.post("/inspecciones", json=cuerpo, headers={"X-API-Key": API_KEY}, name="POST /inspecciones")
