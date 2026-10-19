"""Compara el esquema real de la BD (creado con los scripts SQL) contra los
modelos ORM: tablas y columnas deben coincidir. Uso: python scripts/verificar_esquema.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import inspect  # noqa: E402

from src.core.database import Base, engine  # noqa: E402
from src.models import entities  # noqa: E402,F401


def main() -> int:
    insp = inspect(engine)
    errores = []
    reales = set(insp.get_table_names())
    for nombre, tabla in Base.metadata.tables.items():
        if nombre not in reales:
            errores.append(f"Falta la tabla {nombre}")
            continue
        cols_bd = {c["name"] for c in insp.get_columns(nombre)}
        cols_orm = {c.name for c in tabla.columns}
        if cols_bd != cols_orm:
            errores.append(f"{nombre}: BD-ORM={sorted(cols_bd - cols_orm)} ORM-BD={sorted(cols_orm - cols_bd)}")
    for e in errores:
        print("DIFERENCIA:", e)
    print("Esquema consistente con el modelo ORM." if not errores else f"{len(errores)} diferencias.")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
