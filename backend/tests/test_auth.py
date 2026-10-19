"""Caja negra — autenticación, bloqueo, rate limit, contraseñas y sesión."""

from sqlalchemy import text

from src.core.ratelimit import login_limiter
from tests.conftest import PASSWORDS, auth_headers


def login(client, user="admin", password=None):
    return client.post("/auth/login", data={"username": user, "password": password or PASSWORDS.get(user, "x")})


def test_login_correcto_devuelve_token_y_rol(client):
    r = login(client, "supervisor1")
    assert r.status_code == 200
    assert r.json()["rol"] == "Supervisor" and r.json()["token_type"] == "bearer"


def test_login_password_incorrecta_mensaje_generico(client):
    r1 = login(client, "admin", "mala")
    r2 = login(client, "no_existe", "mala")
    assert r1.status_code == r2.status_code == 401
    assert r1.json()["detail"] == r2.json()["detail"]


def test_usuario_inactivo_no_entra(client, admin_h):
    uid = [u for u in client.get("/usuarios", headers=admin_h).json() if u["username"] == "operador1"][0]["id_usuario"]
    client.patch(f"/usuarios/{uid}", json={"activo": False}, headers=admin_h)
    assert login(client, "operador1").status_code == 401


def test_bloqueo_tras_cinco_fallos_y_423(client):
    for _ in range(5):
        assert login(client, "operador1", "mala").status_code == 401
    assert login(client, "operador1").status_code == 423      # aun con clave correcta


def test_bloqueo_expira(client, db_session):
    for _ in range(5):
        login(client, "operador1", "mala")
    db_session.execute(text("UPDATE usuarios SET bloqueado_hasta='2000-01-01 00:00:00' WHERE username='operador1'"))
    db_session.commit()
    assert login(client, "operador1").status_code == 200


def test_login_exitoso_reinicia_contador(client):
    for _ in range(4):
        login(client, "operador1", "mala")
    assert login(client, "operador1").status_code == 200
    for _ in range(4):
        login(client, "operador1", "mala")
    assert login(client, "operador1").status_code == 200


def test_me_con_token(client):
    r = client.get("/auth/me", headers=auth_headers(client, "gerencia1"))
    assert r.status_code == 200 and r.json()["rol"] == "Gerencia"


def test_sin_token_401(client):
    assert client.get("/auth/me").status_code == 401


def test_token_manipulado_401(client):
    token = auth_headers(client)["Authorization"]
    assert client.get("/auth/me", headers={"Authorization": token + "a"}).status_code == 401


def test_rate_limit_login_429(client, monkeypatch):
    monkeypatch.setattr(login_limiter, "max_calls", 3)
    login_limiter.reset()
    codigos = [login(client, "operador1", "mala").status_code for _ in range(5)]
    assert codigos[-1] == 429


def test_cambiar_password_invalida_tokens_previos(client):
    h = auth_headers(client, "operador1")
    r = client.post("/auth/cambiar-password", headers=h,
                    json={"password_actual": PASSWORDS["operador1"], "password_nueva": "nueva clave larga 2026"})
    assert r.status_code == 204
    assert client.get("/auth/me", headers=h).status_code == 401           # token viejo invalidado
    assert login(client, "operador1", "nueva clave larga 2026").status_code == 200


def test_cambiar_password_actual_incorrecta(client):
    r = client.post("/auth/cambiar-password", headers=auth_headers(client, "operador1"),
                    json={"password_actual": "no", "password_nueva": "nueva clave larga 2026"})
    assert r.status_code == 400


def test_cambiar_password_debil_422(client):
    r = client.post("/auth/cambiar-password", headers=auth_headers(client, "operador1"),
                    json={"password_actual": PASSWORDS["operador1"], "password_nueva": "12345678"})
    assert r.status_code == 422


def test_accesos_quedan_en_auditoria(client, admin_h):
    login(client, "operador1", "mala")
    login(client, "operador1")
    acciones = {a["accion"] for a in client.get("/auditoria", headers=admin_h).json()}
    assert {"login_ok", "login_fallido"} <= acciones


def test_bloqueo_queda_en_auditoria(client, admin_h):
    for _ in range(5):
        login(client, "operador1", "mala")
    acciones = [a["accion"] for a in client.get("/auditoria?accion=cuenta_bloqueada", headers=admin_h).json()]
    assert acciones == ["cuenta_bloqueada"]
