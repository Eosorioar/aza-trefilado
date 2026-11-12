"""Capa de acceso a datos (motor y sesión SQLAlchemy). Soporta MariaDB
(mysql+pymysql) en operación y SQLite en pruebas automatizadas."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from src.core.config import settings

_es_sqlite = settings.database_url.startswith("sqlite")
connect_args = {"check_same_thread": False} if _es_sqlite else {}

engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def init_db() -> None:
    """Crea las tablas si no existen (los scripts SQL formales están en /sql)."""
    from src.models import entities  # noqa: F401
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependencia de FastAPI: entrega una sesión de base de datos y la cierra al terminar la petición."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
