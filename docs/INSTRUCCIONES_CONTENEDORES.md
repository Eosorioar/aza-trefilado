# Despliegue con contenedores (docker compose)

Levanta el sistema completo con tres contenedores: **MariaDB**, **API (FastAPI)** y **frontend (React servido por Nginx)**. Es la forma reproducible de instalar el sistema en una máquina limpia (actividad I3.5 y caso de prueba CI-06).

## Requisitos

| Software | Versión | Verificar con |
|---|---|---|
| Git | cualquiera reciente | `git --version` |
| Docker Desktop (Windows/macOS) o Docker Engine (Linux), con Compose v2 | Compose 2.20 o superior | `docker compose version` |
| Python | 3.12 o superior (solo para generar el `.env`) | `python --version` |

Puertos libres: **5173** (frontend) y **8000** (API). MariaDB no se publica fuera de la red interna de Docker.

## Paso a paso

```cmd
git clone https://github.com/Eosorioar/aza-trefilado.git
cd aza-trefilado

:: 1. Crear el archivo .env con secretos aleatorios (no se sube a Git)
python scripts\gen_env_docker.py

:: 2. Construir y levantar los tres servicios
docker compose up -d --build

:: 3. Ver el estado (db, api y web deben quedar "healthy" o "running")
docker compose ps

:: 4. Crear los usuarios de demostración (las claves se muestran una sola vez: guárdelas)
docker compose run --rm api python -m src.seed

:: 5. Cargar datos simulados del Sistema de Captura (opcional)
docker compose run --rm api python -m src.simulador generar --dias 3
docker compose run --rm api python -m src.simulador cargar-local
```

Abrir **http://localhost:5173** e ingresar con `admin`, `supervisor1`, `operador1` o `gerencia1` y la clave que entregó el paso 4. La comprobación rápida de la API es **http://localhost:8000/health** (debe responder `{"status":"ok"}`).

## Cómo está armado

| Servicio | Imagen | Qué hace |
|---|---|---|
| `db` | `mariadb:11.8` | Crea la base `aza_trefilado` y aplica los scripts `sql/01`, `sql/02` y `sql/03` (tablas, llaves primarias y foráneas). El usuario `aza_app` queda solo con SELECT, INSERT, UPDATE y DELETE (script `docker/db/90_minimo_privilegio.sh`). |
| `api` | `backend/Dockerfile` (Python 3.12) | Corre uvicorn con un usuario sin privilegios. Lee los secretos desde variables de entorno; la imagen no los contiene. |
| `web` | `frontend/Dockerfile` (Node para compilar, Nginx para servir) | Sirve los archivos estáticos con cabeceras de seguridad. `VITE_API_URL` se fija al compilar. |

Datos persistentes en volúmenes: `db_datos` (base de datos) y `evidencia` (carpetas Trigger y PNG).

## Variables (archivo `.env`)

El script `scripts/gen_env_docker.py` crea las obligatorias. Las demás tienen valor por defecto (ver `.env.example`).

| Variable | Uso |
|---|---|
| `MARIADB_ROOT_PASSWORD`, `AZA_DB_PASSWORD` | Contraseñas de root y de `aza_app` |
| `AZA_SECRET_KEY` | Clave de firma del JWT (mínimo 32 caracteres) |
| `AZA_CAPTURE_API_KEY` | API key del Sistema de Captura (mínimo 16 caracteres) |
| `AZA_ENV` | `development` (habilita /docs) o `production` (apaga /docs y activa HSTS; exige HTTPS) |
| `AZA_CORS_ORIGINS` | Orígenes permitidos; si cambia el puerto o el dominio del frontend, se actualiza aquí |
| `VITE_API_URL` | URL de la API que usa el navegador; si cambia, se reconstruye con `docker compose build web` |

## Operación

```cmd
docker compose logs -f api          :: ver los registros de la API
docker compose restart api          :: reiniciar un servicio
docker compose down                 :: detener (los datos se conservan)
docker compose down -v              :: detener y BORRAR la base y la evidencia (empezar de cero)
docker compose exec db mariadb-dump -uroot -p aza_trefilado > respaldo.sql   :: respaldo de la base
```

## Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| `Falta MARIADB_ROOT_PASSWORD en .env` | No existe `.env`: ejecutar `python scripts\gen_env_docker.py` |
| `port is already allocated` | Hay otro programa en 5173 u 8000 (por ejemplo `npm run dev`): detenerlo |
| La web carga pero el login falla con error de red | `AZA_CORS_ORIGINS` o `VITE_API_URL` no coinciden con la URL que se usa en el navegador |
| El contenedor `api` se reinicia | Revisar `docker compose logs api`: casi siempre es un secreto ausente o débil |
| Cambié las contraseñas del `.env` y la base no abre | Las contraseñas de la base se fijan al crearla: usar `docker compose down -v` y volver a levantar |
| Los scripts `sql/` cambiaron y no se aplican | Solo se ejecutan al crear la base por primera vez: `docker compose down -v` |

## Producción

Usar `AZA_ENV=production`, servir por HTTPS con un proxy inverso (Nginx, Caddy o IIS) y poner los dominios reales en `AZA_CORS_ORIGINS` y `VITE_API_URL`. Esta configuración es para demostración y pruebas en una máquina de la empresa; el despliegue en la nube sigue fuera del alcance del proyecto.
