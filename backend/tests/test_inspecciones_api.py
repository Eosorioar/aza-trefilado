"""Caja negra — consulta de inspecciones, vistas por rol, evidencia, trazabilidad."""
import shutil
from datetime import datetime, timedelta

from src.core.config import settings
from src.core.timeutil import ahora_local
from src.simulador import crear_png
from tests.conftest import auth_headers, enviar

T0 = datetime(2026, 10, 14, 8, 0, 0)


def poblar(client, n=6, base=T0, angulos=None):
    for i in range(n):
        enviar(client, i + 1, base + timedelta(minutes=i), (angulos or {}).get(i, 45))


def test_listado_supervisor_ve_historico(client):
    poblar(client)
    assert len(client.get("/inspecciones", headers=auth_headers(client, "supervisor1")).json()) == 6


def test_operador_solo_ve_turno_actual(client):
    poblar(client)                                  # datos de 2026-10-14 (fuera del turno)
    ahora = ahora_local().replace(microsecond=0)
    enviar(client, 99, ahora)
    filas = client.get("/inspecciones", headers=auth_headers(client, "operador1")).json()
    assert len(filas) == 1 and filas[0]["numero_trigger"] == 99


def test_operador_no_puede_ampliar_con_filtros_de_fecha(client):
    poblar(client)
    r = client.get("/inspecciones?fecha_desde=2020-01-01", headers=auth_headers(client, "operador1"))
    assert r.json() == []


def test_filtro_por_estado_y_lote(client, admin_h):
    poblar(client, angulos={1: 120, 2: 120})
    assert len(client.get("/inspecciones?estado=RECHAZADO", headers=admin_h).json()) == 2
    assert len(client.get("/inspecciones?codigo_lote=L-20261014", headers=admin_h).json()) == 6
    assert client.get("/inspecciones?codigo_lote=L-0", headers=admin_h).json() == []


def test_filtro_por_receta_y_fecha(client, admin_h):
    poblar(client)
    assert len(client.get("/inspecciones?nombre_receta=ALAMBRON-8", headers=admin_h).json()) == 6
    assert client.get("/inspecciones?nombre_receta=ALAMBRON-16", headers=admin_h).json() == []
    assert len(client.get("/inspecciones?fecha_desde=2026-10-14T08:03:00", headers=admin_h).json()) == 3
    assert len(client.get("/inspecciones?fecha_hasta=2026-10-14T08:01:00", headers=admin_h).json()) == 2


def test_filtros_combinados_mantienen_el_orden_cronologico(client, admin_h):
    """Con y sin JOIN a lotes/recetas el resultado debe venir de la más reciente a la más antigua."""
    poblar(client, angulos={1: 120, 3: 120, 5: 120})
    sin_join = client.get("/inspecciones?estado=RECHAZADO", headers=admin_h).json()
    con_join = client.get("/inspecciones?estado=RECHAZADO&codigo_lote=L-20261014&nombre_receta=ALAMBRON-8",
                          headers=admin_h).json()
    assert [f["numero_trigger"] for f in sin_join] == [6, 4, 2]
    assert [f["numero_trigger"] for f in con_join] == [6, 4, 2]
    assert client.get("/inspecciones?estado=APROBADO&codigo_lote=L-0", headers=admin_h).json() == []


def test_estado_invalido_422(client, admin_h):
    assert client.get("/inspecciones?estado=XXX", headers=admin_h).status_code == 422


def test_paginacion(client, admin_h):
    poblar(client, 10)
    p1 = client.get("/inspecciones?limit=4&offset=0", headers=admin_h).json()
    p3 = client.get("/inspecciones?limit=4&offset=8", headers=admin_h).json()
    assert len(p1) == 4 and len(p3) == 2
    assert p1[0]["numero_trigger"] == 10                       # orden descendente


def test_limit_fuera_de_rango_422(client, admin_h):
    assert client.get("/inspecciones?limit=100000", headers=admin_h).status_code == 422
    assert client.get("/inspecciones?limit=0", headers=admin_h).status_code == 422


def test_ultima_inspeccion(client, admin_h):
    assert client.get("/inspecciones/ultima", headers=admin_h).json() is None
    poblar(client, 3)
    assert client.get("/inspecciones/ultima", headers=admin_h).json()["numero_trigger"] == 3


def test_detalle_inexistente_404(client, admin_h):
    assert client.get("/inspecciones/999", headers=admin_h).status_code == 404


def test_evidencia_servida(client, admin_h):
    enviar(client, 1, T0)
    carpeta = settings.evidence_dir / "20261014" / "Trigger_0001_20261014_080000"
    carpeta.mkdir(parents=True, exist_ok=True)
    crear_png(carpeta / "resultado_analisis.png", 45)
    try:
        assert client.get("/inspecciones/1", headers=admin_h).json()["tiene_evidencia"] is True
        r = client.get("/inspecciones/1/evidencia", headers=admin_h)
        assert r.status_code == 200 and r.content[:8] == b"\x89PNG\r\n\x1a\n"
    finally:
        shutil.rmtree(settings.evidence_dir / "20261014", ignore_errors=True)


def test_evidencia_inexistente_404(client, admin_h):
    enviar(client, 1, T0)
    assert client.get("/inspecciones/1/evidencia", headers=admin_h).status_code == 404


def test_evidencia_path_traversal_bloqueado(client, admin_h, db_session):
    from src.models.entities import Inspeccion
    enviar(client, 1, T0)
    db_session.query(Inspeccion).update({"ruta_evidencia": "../../../../etc"})
    db_session.commit()
    assert client.get("/inspecciones/1/evidencia", headers=admin_h).status_code == 404


def test_evidencia_requiere_login(client):
    assert client.get("/inspecciones/1/evidencia").status_code == 401


def test_trazabilidad_lote_batch_inspeccion(client, admin_h):
    enviar(client, 1, T0); enviar(client, 2, T0 + timedelta(minutes=2), 120)
    enviar(client, 3, T0 + timedelta(hours=2))
    t = client.get("/lotes/1/trazabilidad", headers=admin_h).json()
    assert t["codigo_lote"] == "L-20261014" and t["total_batches"] == 2 and t["total_inspecciones"] == 3
    assert [b["total"] for b in t["batches"]] == [2, 1]
    assert t["total_rechazadas"] == 1 and t["porcentaje_aprobacion"] == 66.7
    assert t["receta"] == "ALAMBRON-8"


def test_trazabilidad_lote_inexistente_404(client, admin_h):
    assert client.get("/lotes/99/trazabilidad", headers=admin_h).status_code == 404


def test_listar_batches(client, admin_h):
    enviar(client, 1, T0); enviar(client, 2, T0 + timedelta(hours=3))
    assert [b["numero_batch"] for b in client.get("/lotes/1/batches", headers=admin_h).json()] == [1, 2]
    assert client.get("/lotes/99/batches", headers=admin_h).status_code == 404


def test_asignar_receta_a_lote_solo_supervisor_admin(client):
    enviar(client, 1, T0, receta=None)
    assert client.put("/lotes/1/receta", json={"id_receta": 1}, headers=auth_headers(client, "operador1")).status_code == 403
    assert client.put("/lotes/1/receta", json={"id_receta": 1}, headers=auth_headers(client, "supervisor1")).status_code == 200
    assert client.put("/lotes/1/receta", json={"id_receta": 999}, headers=auth_headers(client, "admin")).status_code == 422
    assert client.put("/lotes/9/receta", json={"id_receta": 1}, headers=auth_headers(client, "admin")).status_code == 404


def test_no_se_elimina_lote_con_inspecciones(client, admin_h):
    enviar(client, 1, T0)
    assert client.delete("/lotes/1", headers=admin_h).status_code == 409


def test_se_elimina_lote_vacio(client, admin_h, db_session):
    from datetime import date
    from src.models.entities import Lote
    db_session.add(Lote(codigo_lote="L-VACIO", fecha_produccion=date(2026, 1, 1)))
    db_session.commit()
    assert client.delete("/lotes/1", headers=admin_h).status_code == 204
    assert client.delete("/lotes/1", headers=admin_h).status_code == 404
