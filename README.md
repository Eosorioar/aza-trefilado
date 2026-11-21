# AZA — Sistema Web de Monitoreo y Trazabilidad del Trefilado (v2)

Proyecto Integrado (API_2) · INACAP · Ingeniería en Informática
Cliente: Aceros AZA / Robotic Systems Chile · Equipo: Eduardo Osorio (Product Manager), Saúl Juble y Maximiliano Valdés (desarrolladores)

Aplicación web que registra, clasifica y hace trazable cada barra de alambrón que sale de la trefila: cada carpeta `Trigger_NNNN_YYYYMMDD_HHMMSS` del sistema de captura es una **inspección**; las inspecciones continuas forman un **batch** (nuevo tras 30 minutos sin triggers) y los batches de un día forman un **lote**. Estados: `APROBADO`, `RECHAZADO`, `SIN RECETA`. Roles: Operador, Supervisor, Gerencia (solo lectura) y Administrador. La alarma es solo un registro: no interviene la máquina.

## Estructura

```
backend/     API REST (FastAPI + SQLAlchemy + MariaDB)       251 pruebas, 97 % de cobertura
frontend/    SPA React + Vite, responsiva                     67 pruebas Vitest, 24 pruebas E2E (Playwright)
sql/         Scripts MariaDB separados (00 a 09)
loadtest/    Pruebas de carga, estrés y volumen (Locust)
scripts/     Utilidades (preparar_sonar.py, sonar_fiabilidad.py)
docs/        Instrucciones, diagramas PlantUML, capturas y resultados
resultados/  Resultados de las pruebas de carga (CSV y gráfico)
evidencia/   Evidencias de las pruebas de usabilidad (los videos están en Drive)
sonar-project.properties   Configuración del análisis con SonarQube
```

## Puesta en marcha (Windows, cmd)

Requisitos: Python 3.12–3.14, Node.js 20+, MariaDB 10+ (opcional; por defecto usa SQLite local).

```cmd
:: Backend
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python scripts\gen_env.py
python -m src.seed
python -m src.simulador generar --dias 3
python -m src.simulador cargar-local
uvicorn src.main:app --port 8000

:: Frontend (otra ventana)
cd frontend
npm install
npm run dev
```

La API queda en http://127.0.0.1:8000/docs y la interfaz en http://localhost:5173. Las contraseñas de los usuarios demo se generan al azar y se muestran una sola vez al ejecutar `python -m src.seed`. El archivo `backend\.env` se crea con `gen_env.py`, no se sube al repositorio.

Guías completas: `INSTRUCCIONES_DESPLIEGUE.txt` (instalación y base de datos) y `docs/INSTRUCCIONES_PRUEBAS.md` (cómo ejecutar cada prueba).

## Con contenedores (docker compose)

```cmd
python scripts\gen_env_docker.py
docker compose up -d --build
docker compose run --rm api python -m src.seed
```

Frontend en http://localhost:5173 y API en http://localhost:8000/health. Detalle, variables y solución de problemas en `docs/INSTRUCCIONES_CONTENEDORES.md`.

## Calidad

| Verificación | Resultado |
|---|---|
| pytest (backend) | 251 aprobadas, cobertura 97 % |
| Vitest (frontend) | 67 aprobadas, cobertura 98 % |
| Playwright (E2E) | 24 aprobadas (12 recorridos en escritorio y móvil) |
| Locust | 0 fallos con 200 usuarios concurrentes tras corregir la concurrencia de la ingesta (antes: 23 fallos) |
| ruff y bandit | sin hallazgos |
| SonarQube (18-10-2026) | Quality Gate Passed, 0 issues abiertos (fiabilidad 44 → 0), cobertura 95,9 %, duplicación 0,0 % |
| Usabilidad | ES3: 3 personas ajenas, éxito 90 %, SUS 90,0 (ES2: 6 usuarios, SUS 77,1) |

## Videos (Google Drive)

- Demostración del sistema: https://drive.google.com/file/d/1tudYXOpSgAQmdwaTx34R0lnibU1QfF13/view?usp=drivesdk
- Pruebas de usabilidad (U1 a U6): https://drive.google.com/file/d/1-g1c5bC7atEIUbVTf6gLwdyYIMHy66xI/view?usp=sharing
