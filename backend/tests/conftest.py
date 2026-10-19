"""Fixtures compartidas. Las variables de entorno se fijan ANTES de importar la
aplicación (la configuración falla si faltan secretos). Cada test usa una BD
SQLite temporal y aislada."""
import os
import sys
import tempfile
from datetime import datetime

_TMP = tempfile.mkdtemp(prefix="aza_test_")
os.environ.update({
    "AZA_ENV": "test",
    "AZA_DATABASE_URL": f"sqlite:///{_TMP}/bootstrap.db",
    "AZA_SECRET_KEY": "pytest-only-signing-key-9f8e7d6c5b4a39281716",
    "AZA_CAPTURE_API_KEY": "capture-key-for-tests-0123456789",
    "AZA_BCRYPT_ROUNDS": "4",
    "AZA_EVIDENCE_DIR": f"{_TMP}/RESULTADOS",
    "AZA_LOGIN_RATE_LIMIT": "1000",
})
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from src.core.config import settings  # noqa: E402
from src.core.database import Base, get_db  # noqa: E402
from src.core.ratelimit import login_limiter  # noqa: E402
from src.main import app  # noqa: E402
from src.seed import seed_base  # noqa: E402

PASSWORDS = {
    "admin": "Adm1n#Trefila-2026", "supervisor1": "Sup3r#Trefila-2026",
    "operador1": "Op3ra#Trefila-2026", "gerencia1": "Ger3n#Trefila-2026",
}
CAPTURE_HEADERS = {"x-api-key": settings.capture_api_key}


@pytest.fixture()
def db_session(tmp_path):
    # Por defecto SQLite temporal; con AZA_TEST_DB_URL (MariaDB) se prueba el motor real.
    url_externa = os.environ.get("AZA_TEST_DB_URL")
    if url_externa:
        engine = create_engine(url_externa)
    else:
        engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    from src.models import entities  # noqa: F401
    if url_externa:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    seed_base(db_session, PASSWORDS)
    login_limiter.reset()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def auth_headers(client, username="admin"):
    resp = client.post("/auth/login", data={"username": username, "password": PASSWORDS[username]})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def carpeta(numero: int, fecha: datetime) -> str:
    return f"Trigger_{numero:04d}_{fecha:%Y%m%d}_{fecha:%H%M%S}"


def payload(numero: int, fecha: datetime, angulo: float = 45.0, receta: str = "ALAMBRON-8", **extra):
    body = {"nombre_carpeta": carpeta(numero, fecha),
            "metricas": {"total_frames": 100, "exit_angle_deg": angulo, "angle_confidence": 0.9,
                         "exit_confidence": 0.95}}
    if receta:
        body["nombre_receta"] = receta
    body.update(extra)
    return body


def enviar(client, numero, fecha, angulo=45.0, receta="ALAMBRON-8", **extra):
    return client.post("/inspecciones", json=payload(numero, fecha, angulo, receta, **extra), headers=CAPTURE_HEADERS)


@pytest.fixture()
def admin_h(client):
    return auth_headers(client, "admin")
