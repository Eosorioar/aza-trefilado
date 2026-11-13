"""Regla de agrupación en batches: una corrida continua termina cuando pasan
más de ``gap_minutos`` sin triggers (supuesto del equipo, configurable)."""
from datetime import datetime, timedelta


def requiere_nuevo_batch(ultima_fecha: datetime, nueva_fecha: datetime, gap_minutos: int) -> bool:
    """Indica si pasó más de ``gap_minutos`` entre dos triggers, lo que inicia un batch nuevo."""
    return nueva_fecha - ultima_fecha > timedelta(minutes=gap_minutos)
