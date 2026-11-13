"""Motor de alarmas (RF10). Dispara **una vez por racha**: cuando se
completan exactamente N rechazos consecutivos dentro de un batch. Es solo
registro: el sistema no interviene el proceso de la máquina."""
from typing import List

from src.core.constants import ESTADO_RECHAZADO, TIPO_RECHAZOS_CONSECUTIVOS

__all__ = ["evaluar_rechazos_consecutivos", "construir_descripcion_alarma", "TIPO_RECHAZOS_CONSECUTIVOS"]


def evaluar_rechazos_consecutivos(estados_recientes: List[str], umbral: int) -> bool:
    """estados_recientes: del más reciente al más antiguo (conviene pasar umbral+1).
    True si los últimos ``umbral`` son RECHAZADO y el anterior (si existe) no lo es."""
    if umbral <= 0 or len(estados_recientes) < umbral:
        return False
    if any(e != ESTADO_RECHAZADO for e in estados_recientes[:umbral]):
        return False
    return len(estados_recientes) == umbral or estados_recientes[umbral] != ESTADO_RECHAZADO


def construir_descripcion_alarma(umbral: int, codigo_lote: str, numero_batch: int, angulo: float) -> str:
    """Arma el texto de la alarma con el lote, el batch y el último ángulo de salida."""
    return (f"{umbral} rechazos consecutivos en el lote {codigo_lote}, batch {numero_batch}. "
            f"Último ángulo de salida: {angulo:.1f}°.")
