"""Genera un archivo .env con secretos aleatorios criptográficamente seguros.
Uso:  python scripts/gen_env.py   (no sobrescribe un .env existente)."""
import secrets
import sys
from pathlib import Path

destino = Path(__file__).resolve().parents[1] / ".env"
if destino.exists():
    print(f"{destino} ya existe; no se sobrescribe.")
    sys.exit(0)

destino.write_text(
    "AZA_ENV=development\n"
    "# MariaDB:  mysql+pymysql://USUARIO:CLAVE@127.0.0.1:3306/aza_trefilado?charset=utf8mb4\n"
    "AZA_DATABASE_URL=sqlite:///./aza.db\n"
    f"AZA_SECRET_KEY={secrets.token_urlsafe(48)}\n"
    f"AZA_CAPTURE_API_KEY={secrets.token_urlsafe(24)}\n"
    "AZA_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173\n"
    "AZA_TOKEN_EXPIRE_MINUTES=30\n"
    "AZA_ALARM_THRESHOLD=3\n"
    "AZA_BATCH_GAP_MINUTES=30\n",
    encoding="utf-8",
)
print(f"Creado {destino} con secretos aleatorios.")
