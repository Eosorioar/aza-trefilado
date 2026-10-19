"""Limitador de tasa de ventana deslizante en memoria (mitiga fuerza bruta y
abuso, OWASP API4:2023). Para múltiples réplicas se reemplazaría por Redis."""
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request

from src.core.config import settings


class SlidingWindowLimiter:
    def __init__(self, max_calls: int, window_seconds: int = 60):
        self.max_calls = max_calls
        self.window = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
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
        self._hits.clear()


login_limiter = SlidingWindowLimiter(settings.login_rate_limit_per_min)


def login_rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "desconocida"
    login_limiter.check(ip)
