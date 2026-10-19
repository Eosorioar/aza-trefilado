"""Caja negra — matriz de autorización (RBAC) verificada en el servidor."""
from datetime import datetime

import pytest

from tests.conftest import auth_headers, enviar

T0 = datetime(2026, 10, 14, 8, 0, 0)

# (método, ruta, cuerpo, {rol: código esperado})
CASOS = [
    ("GET", "/usuarios", None, {"Administrador": 200, "Supervisor": 403, "Operador": 403, "Gerencia": 403}),
    ("GET", "/auditoria", None, {"Administrador": 200, "Supervisor": 403, "Operador": 403, "Gerencia": 403}),
    ("GET", "/alarmas/configuracion", None, {"Administrador": 200, "Supervisor": 403, "Operador": 403, "Gerencia": 403}),
    ("GET", "/reportes/dashboard", None, {"Administrador": 200, "Supervisor": 200, "Gerencia": 200, "Operador": 403}),
    ("GET", "/reportes/export", None, {"Administrador": 200, "Supervisor": 200, "Gerencia": 200, "Operador": 403}),
    ("GET", "/recetas", None, {"Administrador": 200, "Supervisor": 200, "Gerencia": 200, "Operador": 200}),
    ("GET", "/lotes", None, {"Administrador": 200, "Supervisor": 200, "Gerencia": 200, "Operador": 200}),
    ("GET", "/inspecciones", None, {"Administrador": 200, "Supervisor": 200, "Gerencia": 200, "Operador": 200}),
    ("GET", "/alarmas", None, {"Administrador": 200, "Supervisor": 200, "Gerencia": 200, "Operador": 200}),
    ("POST", "/recetas", {"nombre_receta": "X", "espesor_mm": 5, "limite_min": 0, "limite_max": 10},
     {"Administrador": 201, "Supervisor": 403, "Operador": 403, "Gerencia": 403}),
    ("POST", "/usuarios", {"username": "nuevo.user", "password": "una clave larga y unica", "rol": "Operador"},
     {"Administrador": 201, "Supervisor": 403, "Operador": 403, "Gerencia": 403}),
    ("PATCH", "/recetas/1", {"activa": True}, {"Administrador": 200, "Supervisor": 403, "Operador": 403, "Gerencia": 403}),
    ("PUT", "/lotes/1/receta", {"id_receta": 1}, {"Administrador": 200, "Supervisor": 200, "Operador": 403, "Gerencia": 403}),
    ("DELETE", "/lotes/1", None, {"Administrador": 409, "Supervisor": 403, "Operador": 403, "Gerencia": 403}),
    ("PATCH", "/alarmas/1/reconocer", {}, {"Administrador": 200, "Supervisor": 200, "Operador": 200, "Gerencia": 403}),
]


def preparar(client):
    for i in range(3):
        enviar(client, i + 1, T0.replace(minute=i), 120)     # genera lote 1, inspecciones y la alarma 1


@pytest.mark.parametrize("metodo,ruta,cuerpo,esperados", CASOS, ids=[f"{c[0]} {c[1]}" for c in CASOS])
@pytest.mark.parametrize("rol_user", ["admin", "supervisor1", "operador1", "gerencia1"])
def test_matriz_rbac(client, metodo, ruta, cuerpo, esperados, rol_user):
    preparar(client)
    h = auth_headers(client, rol_user)
    rol = client.get("/auth/me", headers=h).json()["rol"]
    r = client.request(metodo, ruta, json=cuerpo, headers=h)
    assert r.status_code == esperados[rol], f"{rol} {metodo} {ruta}: {r.status_code} {r.text[:120]}"


@pytest.mark.parametrize("metodo,ruta", [(c[0], c[1]) for c in CASOS])
def test_sin_token_siempre_401(client, metodo, ruta):
    assert client.request(metodo, ruta).status_code == 401
