"""Pruebas del simulador de captura (carga local y por API) y de la evidencia."""
import json
from datetime import date

import httpx
from fastapi.testclient import TestClient

from src import simulador
from src.main import app
from src.models.entities import Batch, Inspeccion, AlarmaEvento, Lote
from tests.conftest import CAPTURE_HEADERS

CAMPOS_REALES = {"total_frames", "scene", "mean_background", "first_exit_frame", "exit_confidence",
                 "circle_cx", "circle_cy", "circle_radius", "circle_method", "circle_support_frames",
                 "angle_frame", "exit_angle_deg", "angle_confidence", "diagnostic_path"}


def test_arbol_generado_tiene_formato_real(tmp_path):
    carpetas = simulador.generar_arbol(tmp_path, dias=2, seed=1, fin=date(2026, 10, 14))
    assert carpetas and all(c.name.startswith("Trigger_") for c in carpetas)
    metricas = json.loads((carpetas[0] / "metricas.json").read_text())
    assert set(metricas) == CAMPOS_REALES
    assert (carpetas[0] / "resultado_analisis.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_generacion_reproducible(tmp_path):
    a = simulador.generar_arbol(tmp_path / "a", dias=1, seed=7, fin=date(2026, 10, 14))
    b = simulador.generar_arbol(tmp_path / "b", dias=1, seed=7, fin=date(2026, 10, 14))
    assert [c.name for c in a] == [c.name for c in b]


def test_carga_local_crea_jerarquia_e_idempotente(client, db_session, tmp_path):
    simulador.generar_arbol(tmp_path, dias=2, seed=3, fin=date(2026, 10, 14))
    r1 = simulador.cargar_local(db_session, tmp_path, "ALAMBRON-8")
    assert r1["creadas"] > 10 and r1["duplicadas"] == 0
    assert db_session.query(Lote).count() == 2
    assert db_session.query(Batch).count() >= 4                       # 2-3 corridas por día
    assert db_session.query(Inspeccion).count() == r1["creadas"]
    r2 = simulador.cargar_local(db_session, tmp_path, "ALAMBRON-8")
    assert r2["creadas"] == 0 and r2["duplicadas"] == r1["creadas"]


def test_racha_mala_genera_alarma(client, db_session, tmp_path):
    simulador.generar_arbol(tmp_path, dias=1, seed=5, fin=date(2026, 10, 14), incluir_racha_mala=True)
    simulador.cargar_local(db_session, tmp_path, "ALAMBRON-8")
    assert db_session.query(AlarmaEvento).count() >= 1


def test_carga_sin_receta(client, db_session, tmp_path):
    simulador.generar_arbol(tmp_path, dias=1, seed=2, fin=date(2026, 10, 14), incluir_racha_mala=False)
    simulador.cargar_local(db_session, tmp_path, None)
    assert {i.estado for i in db_session.query(Inspeccion)} == {"SIN RECETA"}


def test_carga_por_api(client, db_session, tmp_path, monkeypatch):
    simulador.generar_arbol(tmp_path, dias=1, seed=4, fin=date(2026, 10, 14))

    def cliente_falso(base_url, headers, timeout):
        return TestClient(app, base_url="http://testserver", headers=headers)

    monkeypatch.setattr(httpx, "Client", cliente_falso)
    r = simulador.cargar_api("http://x", CAPTURE_HEADERS["x-api-key"], tmp_path, "ALAMBRON-8")
    assert r["creadas"] > 5 and r["errores"] == 0
    assert simulador.cargar_api("http://x", CAPTURE_HEADERS["x-api-key"], tmp_path, "ALAMBRON-8")["creadas"] == 0


def test_carga_api_con_clave_mala_cuenta_errores(client, tmp_path, monkeypatch):
    simulador.generar_arbol(tmp_path, dias=1, seed=4, fin=date(2026, 10, 14), incluir_racha_mala=False)
    monkeypatch.setattr(httpx, "Client", lambda base_url, headers, timeout: TestClient(app, headers=headers))
    r = simulador.cargar_api("http://x", "clave-mala", tmp_path)
    assert r["creadas"] == 0 and r["errores"] > 0
