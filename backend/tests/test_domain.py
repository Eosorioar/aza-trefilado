"""Pruebas unitarias de reglas de negocio puras (caja blanca)."""
from datetime import datetime, timedelta

import pytest

from src.domain.agrupacion import requiere_nuevo_batch
from src.domain.calculo_estado import calcular_estado
from src.domain.motor_alarmas import evaluar_rechazos_consecutivos, construir_descripcion_alarma

R, A = "RECHAZADO", "APROBADO"


@pytest.mark.parametrize("angulo,esperado", [
    (0, "APROBADO"), (45, "APROBADO"), (90, "APROBADO"),
    (90.01, "RECHAZADO"), (-0.01, "RECHAZADO"), (180, "RECHAZADO"),
])
def test_calcular_estado_limites(angulo, esperado):
    assert calcular_estado(angulo, 0, 90) == esperado


@pytest.mark.parametrize("lmin,lmax", [(None, 90), (0, None), (None, None)])
def test_sin_receta(lmin, lmax):
    assert calcular_estado(45, lmin, lmax) == "SIN RECETA"


@pytest.mark.parametrize("estados,umbral,esperado", [
    ([R, R, R], 3, True),
    ([R, R, R, A], 3, True),            # racha exacta: dispara
    ([R, R, R, R], 3, False),           # racha ya notificada: no repite
    ([R, R, A], 3, False),
    ([R, R], 3, False),                 # insuficientes
    ([], 3, False),
    ([R], 1, True),
    ([R, R, R], 0, False),
    ([R, R, R], -1, False),
    ([A, R, R, R], 3, False),
])
def test_motor_alarmas(estados, umbral, esperado):
    assert evaluar_rechazos_consecutivos(estados, umbral) is esperado


def test_descripcion_alarma_contiene_datos():
    texto = construir_descripcion_alarma(3, "L-20261016", 2, 101.55)
    assert "L-20261016" in texto and "batch 2" in texto and "101.5" in texto or "101.6" in texto


@pytest.mark.parametrize("minutos,esperado", [(5, False), (30, False), (31, True), (120, True)])
def test_requiere_nuevo_batch(minutos, esperado):
    base = datetime(2026, 10, 16, 8, 0)
    assert requiere_nuevo_batch(base, base + timedelta(minutes=minutos), 30) is esperado
