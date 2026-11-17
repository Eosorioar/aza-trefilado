"""Caja negra — usuarios, recetas, alarmas, reportes, auditoría y seguridad HTTP."""
import csv
import io
from datetime import datetime, timedelta

from tests.conftest import auth_headers, enviar
from src.seed import seed_base

T0 = datetime(2026, 10, 14, 8, 0, 0)
NUEVO = {"username": "maria.perez", "password": "una frase larga y unica", "rol": "Supervisor"}


# ---- Usuarios ----
def test_crear_usuario_y_login(client, admin_h):
    assert client.post("/usuarios", json=NUEVO, headers=admin_h).status_code == 201
    r = client.post("/auth/login", data={"username": "maria.perez", "password": NUEVO["password"]})
    assert r.status_code == 200 and r.json()["rol"] == "Supervisor"


def test_usuario_duplicado_409(client, admin_h):
    client.post("/usuarios", json=NUEVO, headers=admin_h)
    assert client.post("/usuarios", json=NUEVO, headers=admin_h).status_code == 409


def test_crear_usuario_rol_inexistente_422(client, admin_h):
    assert client.post("/usuarios", json={**NUEVO, "rol": "Dios"}, headers=admin_h).status_code == 422


def test_crear_usuario_con_clave_debil_422(client, admin_h):
    for clave in ("1234", "password", "12345678", "maria.perez2026"):
        assert client.post("/usuarios", json={**NUEVO, "password": clave}, headers=admin_h).status_code == 422


def test_username_con_caracteres_invalidos_422(client, admin_h):
    for nombre in ("a b", "x'; DROP TABLE usuarios;--", "ab", "<script>"):
        assert client.post("/usuarios", json={**NUEVO, "username": nombre}, headers=admin_h).status_code == 422


def test_cambiar_rol_invalida_token(client, admin_h):
    h = auth_headers(client, "operador1")
    uid = [u for u in client.get("/usuarios", headers=admin_h).json() if u["username"] == "operador1"][0]["id_usuario"]
    assert client.patch(f"/usuarios/{uid}", json={"rol": "Supervisor"}, headers=admin_h).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 401


def test_admin_restablece_password_y_desbloquea(client, admin_h):
    for _ in range(5):
        client.post("/auth/login", data={"username": "operador1", "password": "mala"})
    uid = [u for u in client.get("/usuarios", headers=admin_h).json() if u["username"] == "operador1"][0]["id_usuario"]
    assert client.patch(f"/usuarios/{uid}", json={"password": "clave restablecida 2026"}, headers=admin_h).status_code == 200
    assert client.post("/auth/login", data={"username": "operador1", "password": "clave restablecida 2026"}).status_code == 200


def test_actualizar_usuario_inexistente_404(client, admin_h):
    assert client.patch("/usuarios/999", json={"activo": False}, headers=admin_h).status_code == 404


def test_respuesta_usuarios_no_expone_hash(client, admin_h):
    assert "hash" not in client.get("/usuarios", headers=admin_h).text.lower()


# ---- Recetas ----
def test_crear_receta_valida_limites(client, admin_h):
    ok = {"nombre_receta": "R-NUEVA", "espesor_mm": 10, "limite_min": 5, "limite_max": 60}
    assert client.post("/recetas", json=ok, headers=admin_h).status_code == 201
    assert client.post("/recetas", json=ok, headers=admin_h).status_code == 409
    assert client.post("/recetas", json={**ok, "nombre_receta": "R2", "limite_min": 70}, headers=admin_h).status_code == 422
    assert client.post("/recetas", json={**ok, "nombre_receta": "R3", "espesor_mm": -1}, headers=admin_h).status_code == 422


def test_editar_receta(client, admin_h):
    assert client.patch("/recetas/1", json={"limite_max": 80}, headers=admin_h).json()["limite_max"] == 80
    assert client.patch("/recetas/1", json={"limite_min": 95}, headers=admin_h).status_code == 422
    assert client.patch("/recetas/99", json={"activa": False}, headers=admin_h).status_code == 404


def test_recetas_semilla_por_espesor(client, admin_h):
    assert [r["espesor_mm"] for r in client.get("/recetas", headers=admin_h).json()] == [5.5, 8.0, 16.0]


# ---- Alarmas ----
def alarma_creada(client):
    for i in range(3):
        enviar(client, i + 1, T0 + timedelta(minutes=i), 120)


def test_reconocer_alarma_registra_usuario_hora_comentario(client):
    alarma_creada(client)
    h = auth_headers(client, "operador1")
    r = client.patch("/alarmas/1/reconocer", json={"comentario": "Revisado en máquina"}, headers=h)
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["reconocida_por"] is not None and cuerpo["fecha_reconocimiento"] and cuerpo["comentario"] == "Revisado en máquina"


def test_reconocer_dos_veces_409(client):
    alarma_creada(client)
    h = auth_headers(client, "supervisor1")
    client.patch("/alarmas/1/reconocer", headers=h)
    assert client.patch("/alarmas/1/reconocer", headers=h).status_code == 409


def test_reconocer_inexistente_404(client):
    assert client.patch("/alarmas/99/reconocer", headers=auth_headers(client, "operador1")).status_code == 404


def test_listar_solo_pendientes(client, admin_h):
    alarma_creada(client)
    assert len(client.get("/alarmas?solo_pendientes=true", headers=admin_h).json()) == 1
    client.patch("/alarmas/1/reconocer", headers=admin_h)
    assert client.get("/alarmas?solo_pendientes=true", headers=admin_h).json() == []


def test_configuracion_umbral_validada(client, admin_h):
    assert client.patch("/alarmas/configuracion/1", json={"umbral_rechazos_consecutivos": 0}, headers=admin_h).status_code == 422
    assert client.patch("/alarmas/configuracion/1", json={"umbral_rechazos_consecutivos": 5}, headers=admin_h).status_code == 200
    assert client.patch("/alarmas/configuracion/9", json={"activa": True}, headers=admin_h).status_code == 404


# ---- Reportes ----
def test_dashboard_kpis(client):
    for i, ang in enumerate([45, 50, 120, 60]):
        enviar(client, i + 1, T0 + timedelta(minutes=i), ang)
    enviar(client, 9, T0 + timedelta(days=1), 45, receta=None)
    d = client.get("/reportes/dashboard", headers=auth_headers(client, "gerencia1")).json()
    assert d["total_inspecciones"] == 5 and d["total_aprobados"] == 3 and d["total_rechazados"] == 1
    assert d["total_sin_receta"] == 1 and d["tasa_aprobacion"] == 60.0 and d["tasa_rechazo"] == 20.0
    assert d["total_batches"] == 2 and len(d["tendencia_angulo"]) == 2
    assert d["produccion_por_receta"] == [{"receta": "ALAMBRON-8", "total": 4}]


def test_dashboard_vacio(client):
    d = client.get("/reportes/dashboard", headers=auth_headers(client, "supervisor1")).json()
    assert d["total_inspecciones"] == 0 and d["tasa_aprobacion"] == 0.0


def test_dashboard_filtra_por_fecha(client, admin_h):
    enviar(client, 1, T0); enviar(client, 1, T0 + timedelta(days=5))
    d = client.get("/reportes/dashboard?fecha_desde=2026-10-18T00:00:00", headers=admin_h).json()
    assert d["total_inspecciones"] == 1


def test_export_csv_y_auditoria(client, admin_h):
    enviar(client, 1, T0)
    r = client.get("/reportes/export", headers=auth_headers(client, "gerencia1"))
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    filas = list(csv.reader(io.StringIO(r.text)))
    assert filas[0][0] == "id_inspeccion" and len(filas) == 2
    assert [a["accion"] for a in client.get("/auditoria?accion=exportar", headers=admin_h).json()] == ["exportar"]


def test_export_neutraliza_inyeccion_de_formulas(client, admin_h):
    enviar(client, 1, T0, observacion="=HYPERLINK(\"http://malo\")")
    texto = client.get("/reportes/export", headers=admin_h).text
    assert "'=HYPERLINK" in texto


# ---- Auditoría ----
def test_auditoria_registra_cambios_de_admin(client, admin_h):
    client.post("/usuarios", json=NUEVO, headers=admin_h)
    client.patch("/recetas/1", json={"limite_max": 85}, headers=admin_h)
    acciones = {(a["accion"], a["entidad_afectada"]) for a in client.get("/auditoria", headers=admin_h).json()}
    assert {("crear", "usuario"), ("editar", "receta")} <= acciones


def test_auditoria_filtra_por_usuario(client, admin_h):
    client.post("/usuarios", json=NUEVO, headers=admin_h)
    assert client.get("/auditoria?id_usuario=99999", headers=admin_h).json() == []


# ---- Seguridad HTTP ----
def test_cabeceras_de_seguridad(client):
    h = client.get("/health").headers
    assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY"
    assert h["referrer-policy"] == "no-referrer" and h["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in h["content-security-policy"]


def test_cors_rechaza_origen_ajeno(client):
    r = client.options("/inspecciones", headers={"Origin": "http://sitio-malo.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers


def test_cors_permite_origen_configurado(client):
    r = client.options("/inspecciones", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_sql_injection_en_login_no_autentica(client):
    r = client.post("/auth/login", data={"username": "admin' OR '1'='1", "password": "' OR '1'='1"})
    assert r.status_code == 401


def test_sql_injection_en_filtros_es_inofensivo(client, admin_h):
    enviar(client, 1, T0)
    r = client.get("/inspecciones", params={"codigo_lote": "x' OR '1'='1"}, headers=admin_h)
    assert r.status_code == 200 and r.json() == []
    assert len(client.get("/inspecciones", headers=admin_h).json()) == 1


def test_errores_no_exponen_traza(client, admin_h):
    r = client.get("/inspecciones/abc", headers=admin_h)
    assert r.status_code == 422 and "Traceback" not in r.text


def test_openapi_disponible_fuera_de_produccion(client):
    assert client.get("/openapi.json").status_code == 200


# ---- Seed ----
def test_seed_idempotente_y_claves_aleatorias(db_session):
    from src.models.entities import Usuario
    primera = seed_base(db_session)            # BD ya sembrada por 'client'? aquí es nueva
    assert set(primera) == {"admin", "supervisor1", "operador1", "gerencia1"}
    assert len(set(primera.values())) == 4 and all(len(v) >= 12 for v in primera.values())
    assert seed_base(db_session) == {}
    assert db_session.query(Usuario).count() == 4
    assert all(not u.password_hash.startswith(p) for u in db_session.query(Usuario) for p in primera.values())


# ---- Validaciones del paquete 6 (INC-007, INC-008, INC-010) ----
def test_dashboard_y_export_rechazan_rango_invertido_422(client, admin_h):
    q = "fecha_desde=2026-10-20T00:00:00&fecha_hasta=2026-10-10T23:59:59"
    for ruta in ("/reportes/dashboard", "/reportes/export"):
        r = client.get(f"{ruta}?{q}", headers=admin_h)
        assert r.status_code == 422 and "posterior" in r.json()["detail"]
    # un rango válido (incluido un solo día) sigue funcionando
    assert client.get("/reportes/dashboard?fecha_desde=2026-10-14T00:00:00&fecha_hasta=2026-10-14T23:59:59",
                      headers=admin_h).status_code == 200


def test_dashboard_batches_y_alarmas_respetan_el_rango(client, admin_h):
    alarma_creada(client)                                   # 14-oct: batch 1 y una alarma
    for i in range(3):                                      # 20-oct: batch 2 y otra alarma
        enviar(client, 10 + i, T0 + timedelta(days=6, minutes=i), 120)
    todo = client.get("/reportes/dashboard", headers=admin_h).json()
    assert todo["total_batches"] == 2 and todo["total_alarmas"] == 2 and todo["alarmas_pendientes"] == 2
    d = client.get("/reportes/dashboard?fecha_desde=2026-10-18T00:00:00", headers=admin_h).json()
    assert d["total_inspecciones"] == 3 and d["total_batches"] == 1
    assert d["total_alarmas"] == 1 and d["alarmas_pendientes"] == 1
    vacio = client.get("/reportes/dashboard?fecha_desde=2026-11-01T00:00:00", headers=admin_h).json()
    assert vacio["total_batches"] == 0 and vacio["total_alarmas"] == 0 and vacio["alarmas_pendientes"] == 0


def _id_usuario(client, admin_h, nombre):
    return [u for u in client.get("/usuarios", headers=admin_h).json() if u["username"] == nombre][0]["id_usuario"]


def test_no_se_puede_desactivar_ni_degradar_al_ultimo_admin(client, admin_h):
    uid = _id_usuario(client, admin_h, "admin")
    r = client.patch(f"/usuarios/{uid}", json={"activo": False}, headers=admin_h)
    assert r.status_code == 409 and "administrador activo" in r.json()["detail"]
    assert client.patch(f"/usuarios/{uid}", json={"rol": "Supervisor"}, headers=admin_h).status_code == 409
    # sigue activo y con sesión válida
    assert client.get("/auth/me", headers=admin_h).status_code == 200


def test_con_otro_admin_activo_si_se_puede_desactivar(client, admin_h):
    assert client.post("/usuarios", json={"username": "admin.dos", "password": "una frase larga y unica",
                                          "rol": "Administrador"}, headers=admin_h).status_code == 201
    uid = _id_usuario(client, admin_h, "admin")
    otro = _id_usuario(client, admin_h, "admin.dos")
    assert client.patch(f"/usuarios/{uid}", json={"activo": False}, headers=admin_h).status_code == 200
    # ahora el que queda es el último y queda protegido
    h2 = auth_headers_nuevo(client)
    assert client.patch(f"/usuarios/{otro}", json={"activo": False}, headers=h2).status_code == 409


def auth_headers_nuevo(client):
    r = client.post("/auth/login", data={"username": "admin.dos", "password": "una frase larga y unica"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_editar_a_otro_usuario_o_reactivar_admin_no_se_bloquea(client, admin_h):
    uid = _id_usuario(client, admin_h, "operador1")
    assert client.patch(f"/usuarios/{uid}", json={"activo": False}, headers=admin_h).status_code == 200
    adm = _id_usuario(client, admin_h, "admin")
    # un cambio que no quita el rol ni desactiva (p. ej. activo=True) no se bloquea
    assert client.patch(f"/usuarios/{adm}", json={"activo": True}, headers=admin_h).status_code == 200


# ---- INC-011: sin enumeración de usuarios por tiempo de respuesta (CS-07) ----
def test_login_ejecuta_bcrypt_exista_o_no_el_usuario(client, admin_h, monkeypatch):
    from src.api.routers import auth
    llamadas = []
    original = auth.verify_password

    def espia(clave, hash_):
        llamadas.append(hash_)
        return original(clave, hash_)

    monkeypatch.setattr(auth, "verify_password", espia)
    uid = [u for u in client.get("/usuarios", headers=admin_h).json() if u["username"] == "operador1"][0]["id_usuario"]
    client.patch(f"/usuarios/{uid}", json={"activo": False}, headers=admin_h)
    llamadas.clear()
    respuestas = [client.post("/auth/login", data={"username": u, "password": "ClaveCualquiera-123"})
                  for u in ("fantasma", "operador1", "supervisor1")]   # inexistente, inactivo, activo con clave errónea
    assert [r.status_code for r in respuestas] == [401, 401, 401]
    assert len({r.text for r in respuestas}) == 1          # mismo mensaje para los tres
    assert len(llamadas) == 3                              # bcrypt corrió en los tres casos
