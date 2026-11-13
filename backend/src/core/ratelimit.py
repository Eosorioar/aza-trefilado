"""Limitador de tasa de ventana deslizante en memoria (mitiga fuerza bruta y
abuso, OWASP API4:2023). Para múltiples réplicas se reemplazaría por Redis."""
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request

from src.core.config import settings


class SlidingWindowLimiter:
    """Limitador de tasa por clave (por ejemplo, la IP) con ventana deslizante en memoria."""
    def __init__(self, max_calls: int, window_seconds: int = 60):
        """Define el máximo de llamadas permitidas dentro de la ventana de tiempo en segundos."""
        self.max_calls = max_calls
        self.window = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        """Registra una llamada de la clave; responde 429 con Retry-After si supera el máximo."""
        ahora = time.monotonic()
        cola = self._hits[key]
        while cola and ahora - cola[0] > self.window:
            cola.popleft()
        if len(cola) >= self.max_calls:
            retry = max(1, int(self.window - (ahora - cola[0])))
            raise HTTPException(status_code=429, detail="Demasiadas solicitudes. Intente más tarde.",
                                headers={"Retry-After": str(retry)})
        cola.append(ahora)

    def reset(self) -> None:
        """Borra el historial de llamadas (se usa en las pruebas)."""
        self._hits.clear()


login_limiter = SlidingWindowLimiter(settings.login_rate_limit_per_min)


def login_rate_limit(request: Request) -> None:
    """Dependencia que limita los intentos de login por IP (política P4)."""
    ip = request.client.host if request.client else "desconocida"
    login_limiter.check(ip)
