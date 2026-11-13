"""Utilidades de tiempo. Todo el sistema opera en la hora local de la planta
(la misma que usan las carpetas Trigger del sistema de captura), como DATETIME
sin zona. Esto evita desfases entre inspecciones, alarmas y auditoría."""
from datetime import datetime


def ahora_local() -> datetime:
    """Devuelve la hora local de la planta, sin zona horaria."""
    return datetime.now()
