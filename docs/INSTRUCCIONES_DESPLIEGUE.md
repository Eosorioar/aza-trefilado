# Instrucciones de despliegue (Windows, cmd)

Requisitos: Python 3.12–3.14, Node.js 20+, MariaDB 10.x + HeidiSQL.

## 1. Base de datos (MariaDB)
1. En HeidiSQL abra una sesión como `root`.
2. Edite `sql\00_crear_base.sql` y **cambie `CAMBIAR_ESTA_CLAVE`** por una clave propia.
3. Ejecute en este orden (Archivo → Cargar archivo SQL → F9): `00`, `01`, `02`, `03`, `06`.
   (`04` y `05` son de limpieza: eliminan FK y tablas.)

## 2. Backend
```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python scripts\gen_env.py
```
Abra `backend\.env` y deje la línea de MariaDB (descomente y ponga su clave):
`AZA_DATABASE_URL=mysql+pymysql://aza_app:SU_CLAVE@127.0.0.1:3306/aza_trefilado?charset=utf8mb4`

Cree los usuarios de demostración (las contraseñas se generan al azar y **se muestran una sola vez**):
```cmd
python -m src.seed
python -m src.simulador generar --dias 3
python -m src.simulador cargar-local
uvicorn src.main:app --port 8000
```
API y documentación: http://127.0.0.1:8000/docs

Carga por API (segunda vía, con el backend corriendo): `python -m src.simulador cargar-api`

## 3. Frontend
```cmd
cd frontend
npm install
npm run dev
```
Abra http://localhost:5173 e ingrese con un usuario de la tabla de `python -m src.seed`
(`admin`, `supervisor1`, `operador1`, `gerencia1`).

> Si la clave de un usuario se perdió: ingrese como `admin` → Usuarios, o ejecute de nuevo el seed en una BD limpia.
