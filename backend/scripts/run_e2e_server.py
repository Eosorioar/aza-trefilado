"""Levanta una instancia aislada para pruebas E2E / capturas del manual:
BD SQLite temporal, usuarios con contraseñas conocidas y datos simulados."""
import os
import sys
import tempfile
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
tmp = Path(tempfile.mkdtemp(prefix="aza_e2e_"))
CLAVES = {"admin": "Adm1n#E2E-Trefila26", "supervisor1": "Sup3r#E2E-Trefila26",
          "operador1": "Op3ra#E2E-Trefila26", "gerencia1": "Ger3n#E2E-Trefila26"}
os.environ.update({
    "AZA_ENV": "test", "AZA_DATABASE_URL": f"sqlite:///{tmp}/e2e.db",
    "AZA_SECRET_KEY": "e2e-only-signing-key-0123456789abcdef0123456789",
    "AZA_CAPTURE_API_KEY": "e2e-capture-key-0123456789", "AZA_BCRYPT_ROUNDS": "4",
    "AZA_EVIDENCE_DIR": str(tmp / "RESULTADOS"), "AZA_LOGIN_RATE_LIMIT": "1000",
    "AZA_CORS_ORIGINS": "http://localhost:5173,http://127.0.0.1:5173",
})
sys.path.insert(0, str(raiz))

from datetime import datetime, timedelta  # noqa: E402

import uvicorn  # noqa: E402

from src.core.database import SessionLocal, init_db  # noqa: E402
from src.seed import seed_base  # noqa: E402
from src import simulador  # noqa: E402

init_db()
with SessionLocal() as db:
    seed_base(db, CLAVES)
    base = tmp / "RESULTADOS"
    hoy = datetime.now().date()
    simulador.generar_arbol(base, dias=3, seed=11, fin=hoy)
    simulador.cargar_local(db, base, "ALAMBRON-8")
    # Una barra reciente para que el Operador vea datos en su turno
    ahora = datetime.now().replace(microsecond=0)
    from src.schemas.schemas import InspeccionCreate, MetricasIn
    from src.services.ingesta import ingestar
    for i in range(3):
        momento = ahora - timedelta(minutes=2 - i)
        carpeta = base / f"{momento:%Y%m%d}" / f"Trigger_{900 + i:04d}_{momento:%Y%m%d}_{momento:%H%M%S}"
        carpeta.mkdir(parents=True, exist_ok=True)
        simulador.crear_png(carpeta / "resultado_analisis.png", 100 + i)
        ingestar(db, InspeccionCreate(nombre_carpeta=carpeta.name, metricas=MetricasIn(exit_angle_deg=100.0 + i, total_frames=100),
                                      nombre_receta="ALAMBRON-8"))

uvicorn.run("src.main:app", host="127.0.0.1", port=8000, log_level="warning")
