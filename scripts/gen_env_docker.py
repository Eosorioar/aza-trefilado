"""Genera el archivo .env de la raíz para docker compose, con secretos aleatorios.

Uso (desde la raíz del repositorio):  python scripts/gen_env_docker.py
No sobrescribe un .env existente. El archivo .env nunca se sube a Git (está en .gitignore).
"""
import secrets
import sys
from pathlib import Path

DESTINO = Path(__file__).resolve().parents[1] / ".env"


def main() -> int:
    """Crea .env con contraseñas y claves aleatorias; devuelve 1 si el archivo ya existe."""
    if DESTINO.exists():
        print(f"Ya existe {DESTINO}. No se sobrescribe; bórrelo si quiere generar uno nuevo.")
        return 1
    contenido = (
        "# Generado por scripts/gen_env_docker.py. NO subir a Git.\n"
        f"MARIADB_ROOT_PASSWORD={secrets.token_urlsafe(24)}\n"
        f"AZA_DB_PASSWORD={secrets.token_urlsafe(24)}\n"
        f"AZA_SECRET_KEY={secrets.token_urlsafe(48)}\n"
        f"AZA_CAPTURE_API_KEY={secrets.token_urlsafe(24)}\n"
        "AZA_ENV=development\n"
    )
    DESTINO.write_text(contenido, encoding="utf-8")
    print(f"Archivo {DESTINO} creado con secretos aleatorios.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
