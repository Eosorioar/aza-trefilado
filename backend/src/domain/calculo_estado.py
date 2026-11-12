"""Regla de negocio central (RF03): estado de una inspección según el ángulo
de salida y los límites de la receta. Función pura, sin BD ni framework."""
from typing import Optional

from src.core.constants import ESTADO_APROBADO, ESTADO_RECHAZADO, ESTADO_SIN_RECETA

__all__ = ["calcular_estado", "ESTADO_APROBADO", "ESTADO_RECHAZADO", "ESTADO_SIN_RECETA"]


def calcular_estado(angulo: float, limite_min: Optional[float], limite_max: Optional[float]) -> str:
    """Devuelve APROBADO si el ángulo está dentro de los límites de la receta, RECHAZADO si no
    y SIN RECETA si faltan los límites."""
    if limite_min is None or limite_max is None:
        return ESTADO_SIN_RECETA
    if limite_min <= angulo <= limite_max:
        return ESTADO_APROBADO
    return ESTADO_RECHAZADO
