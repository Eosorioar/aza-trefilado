"""Caja negra — ingesta desde el Sistema de Captura (POST /inspecciones)."""
from datetime import datetime, timedelta

import pytest

from src.services.ingesta import parsear_carpeta
from tests.conftest import CAPTURE_HEADERS, enviar, payload

T0 = datetime(2026, 10, 14, 8, 0, 0)


def test_parsear_carpeta():
    assert parsear_carpeta("Trigger_0042_20261014_080500") == (42, datetime(2026, 10, 14, 8, 5, 0))
    with pytest.raises(ValueError):
        parsear_carpeta("carpeta_rara")


def test_crea_lote_dia_batch_e_inspeccion(client):
    r = enviar(client, 1, T0, 45)
    assert r.status_code == 201
    cuerpo = r.json()
    assert cuerpo["estado"] == "APROBADO" and cuerpo["creada"] is True
    assert cuerpo["codigo_lote"] == "L-20261014" and cuerpo["numero_batch"] == 1


@pytest.mark.parametrize("angulo,estado", [(0, "APROBADO"), (90, "APROBADO"), (90.5, "RECHAZADO"), (120, "RECHAZADO")])
def test_estado_segun_limites_receta(client, angulo, estado):
    assert enviar(client, 1, T0, angulo).json()["estado"] == estado


def test_sin_receta(client):
    assert enviar(client, 1, T0, 45, receta=None).json()["estado"] == "SIN RECETA"


def test_idempotencia_misma_carpeta(client, admin_h):
    assert enviar(client, 1, T0).json()["creada"] is True
    r2 = enviar(client, 1, T0)
    assert r2.status_code == 201 and r2.json()["creada"] is False
    assert len(client.get("/inspecciones", headers=admin_h).json()) == 1


def test_mismo_dia_mismo_lote(client):
    a = enviar(client, 1, T0).json()
    b = enviar(client, 2, T0 + timedelta(minutes=3)).json()
    assert a["codigo_lote"] == b["codigo_lote"]


def test_dias_distintos_lotes_distintos(client):
    a = enviar(client, 1, T0).json()
    b = enviar(client, 1, T0 + timedelta(days=1)).json()
    assert a["codigo_lote"] != b["codigo_lote"]


def test_batch_continuo_dentro_del_gap(client):
    assert enviar(client, 1, T0).json()["numero_batch"] == 1
    assert enviar(client, 2, T0 + timedelta(minutes=30)).json()["numero_batch"] == 1


def test_batch_nuevo_pasado_el_gap(client):
    enviar(client, 1, T0)
    assert enviar(client, 2, T0 + timedelta(minutes=31)).json()["numero_batch"] == 2


def test_alarma_tras_tres_rechazos_en_el_mismo_batch(client):
    resultados = [enviar(client, i, T0 + timedelta(minutes=i), 120).json() for i in range(1, 4)]
    assert [r["alarma_generada"] for r in resultados] == [False, False, True]
    assert resultados[2]["id_alarma"] is not None


def test_alarma_una_sola_vez_por_racha(client):
    res = [enviar(client, i, T0 + timedelta(minutes=i), 120).json() for i in range(1, 7)]
    assert sum(r["alarma_generada"] for r in res) == 1


def test_nueva_racha_nueva_alarma(client):
    angulos = [120, 120, 120, 45, 120, 120, 120]
    res = [enviar(client, i + 1, T0 + timedelta(minutes=i), a).json() for i, a in enumerate(angulos)]
    assert sum(r["alarma_generada"] for r in res) == 2


def test_rechazos_en_batches_distintos_no_cuentan_juntos(client):
    enviar(client, 1, T0, 120); enviar(client, 2, T0 + timedelta(minutes=1), 120)
    r = enviar(client, 3, T0 + timedelta(hours=2), 120).json()
    assert r["numero_batch"] == 2 and r["alarma_generada"] is False


def test_umbral_configurable_por_admin(client, admin_h):
    cfg = client.get("/alarmas/configuracion", headers=admin_h).json()[0]
    client.patch(f"/alarmas/configuracion/{cfg['id_config']}", json={"umbral_rechazos_consecutivos": 2}, headers=admin_h)
    res = [enviar(client, i, T0 + timedelta(minutes=i), 120).json() for i in (1, 2)]
    assert res[1]["alarma_generada"] is True


def test_alarma_guarda_angulo_batch_y_lote(client, admin_h):
    for i in range(1, 4):
        enviar(client, i, T0 + timedelta(minutes=i), 101.5)
    alarma = client.get("/alarmas", headers=admin_h).json()[0]
    assert alarma["angulo"] == 101.5 and alarma["numero_batch"] == 1 and alarma["codigo_lote"] == "L-20261014"
    assert alarma["reconocida_por"] is None


def test_metricas_json_crudo_se_conserva(client, admin_h):
    enviar(client, 1, T0, 45)
    detalle = client.get("/inspecciones/1", headers=admin_h).json()
    assert detalle["metricas_json"]["exit_angle_deg"] == 45 and detalle["metricas_json"]["total_frames"] == 100


@pytest.mark.parametrize("nombre", ["Trigger_1_20261014_080000", "Trigger_0001_2026101_080000", "../../etc/passwd",
                                    "Trigger_0001_20261014_080000/../x", "", "x" * 300])
def test_nombre_carpeta_invalido_422(client, nombre):
    body = payload(1, T0)
    body["nombre_carpeta"] = nombre
    assert client.post("/inspecciones", json=body, headers=CAPTURE_HEADERS).status_code == 422


@pytest.mark.parametrize("metricas", [{"total_frames": 100}, {"exit_angle_deg": -1}, {"exit_angle_deg": 360},
                                      {"exit_angle_deg": 45, "exit_confidence": 1.5}, {"exit_angle_deg": "abc"}])
def test_metricas_invalidas_422(client, metricas):
    body = payload(1, T0)
    body["metricas"] = metricas
    assert client.post("/inspecciones", json=body, headers=CAPTURE_HEADERS).status_code == 422


def test_sin_api_key_401(client):
    assert client.post("/inspecciones", json=payload(1, T0)).status_code == 401


def test_api_key_incorrecta_401(client):
    assert client.post("/inspecciones", json=payload(1, T0), headers={"x-api-key": "incorrecta"}).status_code == 401


def test_jwt_de_usuario_no_sirve_como_api_key(client, admin_h):
    assert client.post("/inspecciones", json=payload(1, T0), headers=admin_h).status_code == 401


def test_receta_inexistente_se_trata_sin_receta(client):
    assert enviar(client, 1, T0, 45, receta="NO-EXISTE").json()["estado"] == "SIN RECETA"


def test_metricas_extra_se_ignoran(client):
    body = payload(1, T0)
    body["metricas"]["campo_desconocido"] = "x"
    assert client.post("/inspecciones", json=body, headers=CAPTURE_HEADERS).status_code == 201


def test_receta_del_lote_es_unica_por_dia(client, admin_h):
    enviar(client, 1, T0, 45, receta="ALAMBRON-8")
    r = enviar(client, 2, T0 + timedelta(minutes=1), 45, receta="ALAMBRON-16")  # se ignora: ya hay receta del día
    assert r.status_code == 201
    insp = client.get("/inspecciones", headers=admin_h).json()
    assert {i["nombre_receta"] for i in insp} == {"ALAMBRON-8"}
