"""Datos base: roles, recetas por espesor, configuración de alarma y usuarios.
Las contraseñas de demostración **no están en el código**: se generan de forma
aleatoria (o se reciben por parámetro / variables AZA_SEED_<USUARIO>_PASSWORD)
y se imprimen una sola vez al ejecutar ``python -m src.seed``."""
import os
import secrets
from typing import Dict, Optional

from sqlalchemy.orm import Session

from src.core import constants as C
from src.core.config import settings
from src.core.database import SessionLocal, init_db
from src.core.security import hash_password
from src.models.entities import Rol, Usuario, Receta, ConfiguracionAlarma

ROLES = {
    C.ROL_OPERADOR: "Operador de línea en turno: monitoreo y reconocimiento de alarmas",
    C.ROL_SUPERVISOR: "Supervisor de producción: análisis, reportes y recetas del día",
    C.ROL_GERENCIA: "Gerencia: KPIs, tendencias y exportación (solo lectura)",
    C.ROL_ADMIN: "Administrador: usuarios, recetas, configuración y auditoría",
}
USUARIOS_DEMO = {
    "admin": C.ROL_ADMIN, "supervisor1": C.ROL_SUPERVISOR,
    "operador1": C.ROL_OPERADOR, "gerencia1": C.ROL_GERENCIA,
}
# Espesores reales de alambrón (5.5 / 8 / 16 mm). Ventana útil de frames
# supuesta por el equipo (ajustable por el Administrador).
RECETAS = [
    ("ALAMBRON-5.5", 5.5, 0.0, 90.0, 10, 70),
    ("ALAMBRON-8", 8.0, 0.0, 90.0, 15, 80),
    ("ALAMBRON-16", 16.0, 0.0, 90.0, 20, 90),
]


def _password_para(usuario: str, explicitas: Optional[Dict[str, str]]) -> str:
    """Elige la contraseña de un usuario demo: explícita, de la variable AZA_SEED_<USUARIO>_PASSWORD o aleatoria."""
    if explicitas and usuario in explicitas:
        return explicitas[usuario]
    return os.environ.get(f"AZA_SEED_{usuario.upper()}_PASSWORD") or secrets.token_urlsafe(12)


def seed_base(db: Session, passwords: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Idempotente. Devuelve {usuario: contraseña} de los usuarios creados."""
    credenciales: Dict[str, str] = {}
    for nombre, desc in ROLES.items():
        if not db.query(Rol).filter(Rol.nombre_rol == nombre).first():
            db.add(Rol(nombre_rol=nombre, descripcion=desc))
    db.flush()
    for nombre, espesor, lmin, lmax, f_ini, f_fin in RECETAS:
        if not db.query(Receta).filter(Receta.nombre_receta == nombre).first():
            db.add(Receta(nombre_receta=nombre, espesor_mm=espesor, materialidad="Acero al carbono",
                          limite_min=lmin, limite_max=lmax, frame_util_inicio=f_ini, frame_util_fin=f_fin))
    if not db.query(ConfiguracionAlarma).first():
        db.add(ConfiguracionAlarma(nombre="rechazos_consecutivos",
                                   umbral_rechazos_consecutivos=settings.alarm_threshold))
    for username, rol in USUARIOS_DEMO.items():
        if db.query(Usuario).filter(Usuario.username == username).first():
            continue
        clave = _password_para(username, passwords)
        id_rol = db.query(Rol).filter(Rol.nombre_rol == rol).first().id_rol
        db.add(Usuario(username=username, password_hash=hash_password(clave), id_rol=id_rol))
        credenciales[username] = clave
    db.commit()
    return credenciales


def main() -> None:
    """Crea roles, recetas, configuración y usuarios demo; muestra las contraseñas generadas una sola vez."""
    init_db()
    with SessionLocal() as db:
        creds = seed_base(db)
    if creds:
        print("Usuarios de demostración creados (guarde estas contraseñas; no se vuelven a mostrar):")
        for usuario, clave in creds.items():
            print(f"  {usuario:<12} {clave}")
    else:
        print("Datos base ya existentes; no se crearon usuarios nuevos.")


if __name__ == "__main__":
    main()
