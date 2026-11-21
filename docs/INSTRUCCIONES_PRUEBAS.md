# Instrucciones para ejecutar y evidenciar las pruebas (para el video)

Ejecute cada bloque en vivo y tome captura de pantalla de la salida.

## A. Pruebas unitarias e integración — backend (caja blanca/negra)
```cmd
cd backend
.venv\Scripts\activate
pytest --cov=src --cov-report=term-missing --cov-report=xml
ruff check src tests
bandit -q -r src
```
Esperado: `251 passed`, cobertura ≈ 97 %, ruff y bandit sin hallazgos.
Contra MariaDB real (opcional): cree la BD `aza_test` y ejecute
`set AZA_TEST_DB_URL=mysql+pymysql://aza_test:CLAVE@127.0.0.1:3306/aza_test?charset=utf8mb4 && pytest`

## B. Pruebas de componentes — frontend
```cmd
cd frontend
npm run coverage
```
Esperado: `67 passed`, cobertura ≈ 98 % (genera `coverage\lcov.info` para Sonar).

## C. Prueba de navegabilidad (E2E con Playwright)
```cmd
cd frontend
npx playwright install chromium
npm run e2e
npx playwright show-report e2e-report
```
Levanta solo el backend (BD temporal con datos simulados) y el frontend. 12 casos × 2 dispositivos
(escritorio y móvil) = 24 pruebas.

## D. Pruebas de carga, estrés y volumen (Locust)
Con el backend corriendo y datos cargados:
```cmd
pip install locust
set AZA_LOAD_USER=supervisor1
set AZA_LOAD_PASSWORD=<clave de supervisor1>
set AZA_CAPTURE_API_KEY=<valor de .env>
mkdir resultados
rem Carga (nominal):   30 usuarios, 2 min
locust -f loadtest\locustfile.py --host http://127.0.0.1:8000 --headless -u 30 -r 5 -t 2m --csv resultados\carga
rem Estrés: subir hasta 200 usuarios para encontrar el punto de quiebre
locust -f loadtest\locustfile.py --host http://127.0.0.1:8000 --headless -u 200 -r 20 -t 3m --csv resultados\estres
rem Volumen: cargar 5.000+ inspecciones y repetir el escenario de carga
python -m src.simulador generar --dias 30
python -m src.simulador cargar-api
```
Nota: subir `AZA_LOGIN_RATE_LIMIT` (p. ej. 100000) en `.env` mientras dure la prueba, porque el
límite de 10 logins/min por IP bloquea a los usuarios virtuales (comportamiento de seguridad esperado).
Observación medida: el login tarda ~2 s con 30 usuarios concurrentes por el costo de bcrypt (diseño intencional).

## E. SonarQube (caja blanca)
1. Inicie SonarQube (`bin\windows-x86-64\StartSonar.bat`) → http://localhost:9000 → cree proyecto `aza-trefilado` y un token.
2. Genere cobertura (A y B). Desde la raíz del proyecto:
```cmd
sonar-scanner -Dsonar.host.url=http://localhost:9000 -Dsonar.token=<TOKEN>
```
3. Capture: Quality Gate, Bugs, Vulnerabilities, Security Hotspots, Code Smells, Coverage, Duplications.
4. Para el análisis «antes/después», ejecute primero la versión v1 (ES3) y luego esta.

## F. Pruebas de seguridad rápidas (para la sección de seguridad)
- Fuerza bruta: 5 clics con clave errónea → cuenta bloqueada 15 min (423).
- `/docs` muestra la API; el rol Operador no accede a `/usuarios` (403).
- Cabeceras: `curl -I http://127.0.0.1:8000/health`.

## G. Guion sugerido del video (≈ 8 min)
1. Arquitectura y modelo Lote→Batch→Inspección (diagrama).  2. Simulador: generar y cargar (local y API).
3. Login por rol y menú según rol.  4. Monitor + alarma + reconocer.  5. Historial, trazabilidad y detalle (JSON + imagen).
6. Dashboard, exportar CSV.  7. Admin: usuarios (política de claves), recetas, auditoría.
8. Responsivo (F12 → modo móvil).  9. Ejecución en vivo de pytest, Vitest, Playwright, Locust y Sonar.
