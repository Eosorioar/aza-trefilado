"""
Punto de entrada de la API REST — Sistema Web de Monitoreo y Trazabilidad del
Trefilado (Aceros AZA / Robotic Systems Chile). Arquitectura API-first con
OpenAPI en /docs (deshabilitado en producción).
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from src.api.routers import auth, usuarios, recetas, lotes, inspecciones, alarmas, reportes, auditoria
from src.core.config import settings
from src.core.database import init_db

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Crea las tablas al iniciar la aplicación si aún no existen."""
    init_db()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="AZA — Monitoreo y Trazabilidad del Trefilado",
    description="API REST del sistema de monitoreo y trazabilidad del trefilado (Aceros AZA / Robotic Systems Chile).",
    version="2.0.0",
    docs_url=None if settings.is_prod else "/docs",
    redoc_url=None if settings.is_prod else "/redoc",
    openapi_url=None if settings.is_prod else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
    "Cache-Control": "no-store",
}
RUTAS_DOCS = ("/docs", "/redoc", "/openapi.json")


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next):
    """Agrega las cabeceras de seguridad HTTP a cada respuesta (CSP, nosniff, DENY y HSTS en producción)."""
    response = await call_next(request)
    for nombre, valor in SECURITY_HEADERS.items():
        response.headers[nombre] = valor
    if not request.url.path.startswith(RUTAS_DOCS):
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    if settings.is_prod:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


for _router in (auth, usuarios, recetas, lotes, inspecciones, alarmas, reportes, auditoria):
    app.include_router(_router.router)


@app.get("/health", tags=["Salud"])
def health():
    """Comprobación de salud para monitoreo y despliegue."""
    return {"status": "ok"}
