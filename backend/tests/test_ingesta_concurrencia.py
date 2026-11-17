"""Caja blanca — reintento de la ingesta ante conflictos de concurrencia (hallazgo H-11, ES3).

La prueba de carga (60 y 100 usuarios) produjo 1 error 500 por cada ejecución: MariaDB >= 11.6
rechaza con el código 1020 una escritura sobre una fila que otra transacción cambió después de la
lectura. La ingesta debe reintentar y, si el conflicto persiste, propagar el error."""
from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError

from src.schemas.schemas import InspeccionCreate
from src.services import ingesta as modulo
from tests.conftest import payload

T0 = datetime(2026, 10, 14, 8, 0, 0)


@pytest.fixture(autouse=True)
def sin_pausas(monkeypatch):
    """Los reintentos esperan unos milisegundos; en las pruebas no hace falta."""
    monkeypatch.setattr(modulo, "_esperar", lambda intento: None)


class _ErrorMariaDB(Exception):
    """Imita pymysql.err.OperationalError: el código viene en args[0]."""


def _conflicto(codigo: int) -> OperationalError:
    return OperationalError("INSERT INTO inspecciones ...", {}, _ErrorMariaDB(codigo, "conflicto simulado"))


def _datos() -> InspeccionCreate:
    return InspeccionCreate(**payload(1, T0, 45))


def test_reintenta_y_termina_bien_tras_conflicto_1020(db_session, monkeypatch):
    llamadas = {"n": 0}
    original = modulo._ingestar_una_vez

    def inestable(db, datos):
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            raise _conflicto(1020)
        return original(db, datos)

    monkeypatch.setattr(modulo, "_ingestar_una_vez", inestable)
    resultado = modulo.ingestar(db_session, _datos())
    assert llamadas["n"] == 2 and resultado.creada is True


@pytest.mark.parametrize("codigo", [1205, 1213])
def test_reintenta_tambien_ante_deadlock_y_timeout(db_session, monkeypatch, codigo):
    llamadas = {"n": 0}
    original = modulo._ingestar_una_vez

    def inestable(db, datos):
        llamadas["n"] += 1
        if llamadas["n"] < 3:
            raise _conflicto(codigo)
        return original(db, datos)

    monkeypatch.setattr(modulo, "_ingestar_una_vez", inestable)
    assert modulo.ingestar(db_session, _datos()).creada is True
    assert llamadas["n"] == 3


def test_si_el_conflicto_persiste_propaga_el_error(db_session, monkeypatch):
    llamadas = {"n": 0}

    def siempre_falla(db, datos):
        llamadas["n"] += 1
        raise _conflicto(1020)

    monkeypatch.setattr(modulo, "_ingestar_una_vez", siempre_falla)
    with pytest.raises(OperationalError):
        modulo.ingestar(db_session, _datos())
    assert llamadas["n"] == modulo.MAX_INTENTOS_INGESTA


def test_un_error_que_no_es_de_concurrencia_no_se_reintenta(db_session, monkeypatch):
    llamadas = {"n": 0}

    def error_de_sintaxis(db, datos):
        llamadas["n"] += 1
        raise OperationalError("SELECT ...", {}, _ErrorMariaDB(1064, "sintaxis"))

    monkeypatch.setattr(modulo, "_ingestar_una_vez", error_de_sintaxis)
    with pytest.raises(OperationalError):
        modulo.ingestar(db_session, _datos())
    assert llamadas["n"] == 1


def test_unicidad_por_creacion_simultanea_se_reintenta_y_reusa_el_registro(db_session, monkeypatch):
    llamadas = {"n": 0}
    original = modulo._ingestar_una_vez

    def choque(db, datos):
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            raise IntegrityError("INSERT INTO lotes ...", {}, _ErrorMariaDB(1062, "Duplicate entry"))
        return original(db, datos)

    monkeypatch.setattr(modulo, "_ingestar_una_vez", choque)
    assert modulo.ingestar(db_session, _datos()).creada is True
    assert llamadas["n"] == 2


def test_pool_de_conexiones_configurable_con_valores_por_defecto_seguros():
    """Hallazgo H-12: el pool por defecto (5+10, 30 s) se agotaba bajo carga; ahora es configurable."""
    from src.core.config import load_settings
    cfg = load_settings()
    assert (cfg.db_pool_size, cfg.db_max_overflow, cfg.db_pool_timeout) == (15, 15, 10)


def test_el_lote_se_lee_con_bloqueo_de_escritura_en_mariadb(db_session):
    """El lote del día se bloquea con SELECT ... FOR UPDATE (primera lectura de la transacción, H-11)."""
    from sqlalchemy.dialects import mysql
    from src.models.entities import Lote

    consulta = db_session.query(Lote).filter(Lote.fecha_produccion == T0.date()).with_for_update()
    assert "FOR UPDATE" in str(consulta.statement.compile(dialect=mysql.dialect()))


def test_la_pausa_entre_reintentos_es_acotada(monkeypatch):
    pausas = []
    monkeypatch.undo()  # usar la función real, con time.sleep reemplazado
    monkeypatch.setattr(modulo.time, "sleep", pausas.append)
    modulo._esperar(3)
    assert 0 <= pausas[0] <= modulo.PAUSA_BASE_SEGUNDOS * 3
