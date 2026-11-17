"""
Configuración central. Lee variables de entorno y, si existe, el archivo
``.env`` de la raíz del backend (las variables ya definidas en el entorno
tienen prioridad). La aplicación **no arranca** si faltan secretos o son
débiles (política de secretos, ES2 v2 §Seguridad).
"""
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parents[2]
SECRETOS_PROHIBIDOS = {"changeme", "secret", "dev-secret-key", "dev-capture-key", "cambiar"}


class ConfigError(RuntimeError):
    """Configuración inválida o secreto ausente/débil."""


def _parse_dotenv(path: Path) -> Dict[str, str]:
    """Lee un archivo .env simple (CLAVE=valor) y devuelve un diccionario; ignora comentarios."""
    valores: Dict[str, str] = {}
    if not path.is_file():
        return valores
    for linea in path.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, _, valor = linea.partition("=")
        valores[clave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def _cargar_entorno() -> Dict[str, str]:
    """Combina el .env con las variables AZA_* del sistema (estas tienen prioridad)."""
    entorno = _parse_dotenv(BASE_DIR / ".env")
    entorno.update({k: v for k, v in os.environ.items() if k.startswith("AZA_")})
    return entorno


def _secreto(entorno: Dict[str, str], clave: str, minimo: int) -> str:
    """Obtiene un secreto obligatorio y rechaza valores cortos o de ejemplo (política P15)."""
    valor = entorno.get(clave, "")
    if not valor:
        raise ConfigError(f"Falta la variable obligatoria {clave}. Ejecute: python scripts/gen_env.py")
    if len(valor) < minimo or any(p in valor.lower() for p in SECRETOS_PROHIBIDOS):
        raise ConfigError(f"{clave} es débil (mínimo {minimo} caracteres y sin valores de ejemplo).")
    return valor


@dataclass(frozen=True)
class Settings:
    """Configuración inmutable de la aplicación, cargada una sola vez al iniciar."""
    env: str
    database_url: str
    secret_key: str
    capture_api_key: str
    algorithm: str
    token_expire_minutes: int
    cors_origins: List[str]
    alarm_threshold: int
    batch_gap_minutes: int
    max_login_attempts: int
    lockout_minutes: int
    login_rate_limit_per_min: int
    bcrypt_rounds: int
    password_min_length: int
    evidence_dir: Path
    db_pool_size: int
    db_max_overflow: int
    db_pool_timeout: int

    @property
    def is_prod(self) -> bool:
        """Indica si el entorno es de producción (apaga /docs y activa HSTS)."""
        return self.env == "production"


def _entero(entorno: Dict[str, str], clave: str, defecto: int) -> int:
    """Lee una variable entera con valor por defecto; falla con un mensaje claro si no es un número."""
    try:
        return int(entorno.get(clave, defecto))
    except ValueError as exc:
        raise ConfigError(f"{clave} debe ser un número entero.") from exc


def load_settings() -> Settings:
    """Construye la configuración a partir del entorno; no arranca si faltan secretos o son débiles."""
    e = _cargar_entorno()
    origenes = e.get("AZA_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return Settings(
        env=e.get("AZA_ENV", "development"),
        database_url=e.get("AZA_DATABASE_URL", "sqlite:///./aza.db"),
        secret_key=_secreto(e, "AZA_SECRET_KEY", 32),
        capture_api_key=_secreto(e, "AZA_CAPTURE_API_KEY", 16),
        algorithm="HS256",
        token_expire_minutes=_entero(e, "AZA_TOKEN_EXPIRE_MINUTES", 30),
        cors_origins=[o.strip() for o in origenes.split(",") if o.strip() and o.strip() != "*"],
        alarm_threshold=_entero(e, "AZA_ALARM_THRESHOLD", 3),
        batch_gap_minutes=_entero(e, "AZA_BATCH_GAP_MINUTES", 30),
        max_login_attempts=_entero(e, "AZA_MAX_LOGIN_ATTEMPTS", 5),
        lockout_minutes=_entero(e, "AZA_LOCKOUT_MINUTES", 15),
        login_rate_limit_per_min=_entero(e, "AZA_LOGIN_RATE_LIMIT", 10),
        bcrypt_rounds=_entero(e, "AZA_BCRYPT_ROUNDS", 12),
        password_min_length=_entero(e, "AZA_PASSWORD_MIN_LENGTH", 8),
        evidence_dir=Path(e.get("AZA_EVIDENCE_DIR", str(BASE_DIR / "RESULTADOS"))).resolve(),
        # Pool de conexiones a MariaDB (ES3, hallazgo H-12): el valor por defecto de SQLAlchemy (5+10, espera
        # de 30 s) quedaba por debajo de los 40 hilos que atienden peticiones y agotaba el pool bajo carga.
        db_pool_size=_entero(e, "AZA_DB_POOL_SIZE", 15),
        db_max_overflow=_entero(e, "AZA_DB_MAX_OVERFLOW", 15),
        db_pool_timeout=_entero(e, "AZA_DB_POOL_TIMEOUT", 10),
    )


settings = load_settings()
