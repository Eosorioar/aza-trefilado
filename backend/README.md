# AZA — Backend del Sistema Web de Monitoreo y Trazabilidad del Trefilado

API REST del proyecto **Sistema Web de Monitoreo y Trazabilidad del Trefilado**
(Aceros AZA / Robotic Systems Chile), construida en el marco de la asignatura
con Proyecto Integrado (API_2), siguiendo el diseño documentado en **ES2**
(arquitectura 4+1, modelo de datos, seguridad y plan de pruebas).

## 1. Stack tecnológico

| Componente        | Tecnología                     |
|--------------------|---------------------------------|
| Lenguaje           | Python 3.12                    |
| Framework API      | FastAPI                        |
| ORM                | SQLAlchemy 2.x                 |
| Base de datos (dev)| SQLite (archivo local `aza.db`)|
| Base de datos (prod)| PostgreSQL (ver `AZA_DATABASE_URL`) |
| Autenticación      | JWT (python-jose) + bcrypt     |
| Testing            | pytest + httpx (TestClient)    |

> La base de datos se abstrae mediante SQLAlchemy: para producción basta con
> cambiar `AZA_DATABASE_URL` a una cadena de conexión PostgreSQL, sin tocar
> el código de modelos ni de los routers.

## 2. Instalación y ejecución local

```bash
# 1. Crear entorno virtual (recomendado)
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Copiar variables de entorno de ejemplo
cp .env.example .env
# Editar .env y ajustar SECRET_KEY / CAPTURE_API_KEY antes de exponer el servicio

# 4. Cargar datos base y datos simulados de demostración
python3 -m src.seed

# 5. Levantar el servidor de desarrollo
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

La documentación interactiva de la API queda disponible en:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Usuarios de demostración (creados por `src/seed.py`)

| Usuario       | Contraseña | Rol            |
|---------------|-----------|----------------|
| `admin`       | `1234`    | Administrador  |
| `supervisor1` | `1234`    | Supervisor     |
| `operador1`   | `1234`    | Operador       |

> Estas credenciales son solo para demostración académica. En un despliegue
> real deben cambiarse inmediatamente (ver ES2 §7 — seguridad).

## 3. Ejecución con Docker

```bash
docker build -t aza-backend .
docker run -p 8000:8000 --env-file .env aza-backend
```

## 4. Ejecución de pruebas

El proyecto incluye 52 pruebas (unitarias e integración) que cubren cálculo
de estado, motor de alarmas, autenticación, control de acceso por rol (RBAC),
registro de inspecciones, trazabilidad de lotes, gestión de recetas/usuarios,
exportación y auditoría (ver plan de pruebas, ES2 §8).

```bash
# Ejecutar toda la suite
python3 -m pytest tests/ -v

# Ejecutar con reporte de cobertura
pip install pytest-cov
python3 -m pytest tests/ --cov=src --cov-report=term-missing
```

Estado actual: **52/52 pruebas exitosas, 91% de cobertura de código** (ver
`evidencia_pruebas.txt` en este mismo directorio para el detalle completo).

## 5. Estructura del proyecto

```
backend/
├─ src/
│  ├─ main.py            # Punto de entrada FastAPI
│  ├─ seed.py             # Datos base + simulador de inspecciones
│  ├─ core/                # Configuración, base de datos, seguridad
│  ├─ models/              # Entidades ORM (SQLAlchemy)
│  ├─ schemas/             # Contratos Pydantic de la API
│  ├─ domain/               # Lógica de negocio pura (cálculo de estado, alarmas)
│  └─ api/
│     ├─ deps.py            # Autenticación y RBAC
│     └─ routers/           # Endpoints agrupados por dominio funcional
├─ tests/                  # Suite de pruebas pytest
├─ requirements.txt
├─ Dockerfile
└─ .env.example
```

## 6. Endpoints principales

| Método | Ruta                          | Rol requerido                | Descripción |
|--------|-------------------------------|-------------------------------|-------------|
| POST   | `/auth/login`                 | Público                       | Autenticación, retorna JWT |
| GET    | `/auth/me`                    | Autenticado                   | Datos del usuario actual |
| POST   | `/inspecciones`               | API key de captura             | Registrar resultado de inspección (HU14) |
| GET    | `/inspecciones/ultima`        | Autenticado                   | Última inspección (vista Operador, RF04) |
| GET    | `/inspecciones`               | Autenticado                   | Histórico con filtros (RF05) |
| GET    | `/lotes/{id}/trazabilidad`    | Autenticado                   | Trazabilidad completa de un lote (HU08) |
| GET    | `/alarmas`                    | Autenticado                   | Listado de alarmas |
| PATCH  | `/alarmas/{id}/revisar`       | Autenticado                   | Marcar alarma revisada |
| GET    | `/reportes/dashboard`         | Supervisor, Administrador     | Indicadores agregados (RF06) |
| GET    | `/reportes/export`            | Supervisor, Administrador     | Exportación CSV (RF11) |
| GET/POST/PATCH | `/usuarios`, `/recetas`, `/lotes` | Administrador (según acción) | Gestión (HU09, HU10, HU11) |
| GET    | `/auditoria`                  | Administrador                 | Log de auditoría (HU13) |

La lista completa y probable de cada endpoint (parámetros, esquemas de
entrada/salida) está documentada automáticamente en `/docs`.

## 7. Supuestos académicos declarados

Siguiendo lo indicado en el desafío (Aceros AZA / Robotic Systems Chile):

- Los datos de inspección utilizados por defecto (`src/seed.py`) son
  **simulados** y no representan cifras reales de producción.
- No se implementa carga real de imágenes de evidencia; el campo
  `carpeta_evidencia` almacena únicamente una referencia simulada (ver ES1
  §10 y ES2 §6.4 para la justificación de esta decisión).
- El umbral de alarma por defecto (3 rechazos consecutivos) es configurable
  por el Administrador y debe validarse con la contraparte real del negocio.
