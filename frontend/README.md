# AZA — Frontend del Sistema Web de Monitoreo y Trazabilidad del Trefilado

Frontend en React (Vite) que consume la API REST del backend documentada en
ES2/ES3, implementando los wireframes de ES2: Login, Vista Operador
(tiempo real), Dashboard Supervisor (históricos e indicadores) y Panel
Administrador (usuarios, recetas, lotes, alarmas, auditoría).

## 1. Stack tecnológico

- React 19 + Vite
- React Router (enrutamiento y protección de rutas por rol)
- Axios (cliente HTTP con interceptor de JWT)
- Recharts (gráficos del dashboard)

## 2. Instalación y ejecución local

```bash
npm install
cp .env.example .env      # ajustar VITE_API_URL si el backend no corre en localhost:8000
npm run dev
```

La aplicación queda disponible en `http://localhost:5173`. Debe estar
corriendo el backend (ver `../backend/README.md`) para poder autenticarse.

## 3. Build de producción

```bash
npm run build      # genera ./dist (sitio estático)
npm run preview    # sirve el build localmente para verificarlo
```

## 4. Ejecución con Docker (build estático + nginx)

```bash
docker build -t aza-frontend .
docker run -p 8080:80 aza-frontend
```

## 5. Estructura del proyecto

```
frontend/
├─ src/
│  ├─ main.jsx / App.jsx     # enrutamiento raíz
│  ├─ services/api.js         # cliente HTTP (axios + interceptor JWT)
│  ├─ context/AuthContext.jsx # sesión, login/logout
│  ├─ components/             # TopBar, ProtectedRoute, AlarmBanner, KpiCard, EstadoBadge, AdminLayout
│  └─ pages/
│     ├─ LoginPage.jsx
│     ├─ OperadorPage.jsx      # HU02, HU03, HU04
│     ├─ SupervisorPage.jsx    # HU05, HU06, HU07, HU08
│     └─ Admin*Page.jsx        # HU09, HU10, HU11, HU12, HU13
├─ .env.example
└─ Dockerfile
```

## 6. Enrutamiento por rol

| Ruta                | Rol requerido                          |
|----------------------|------------------------------------------|
| `/login`             | Público                                  |
| `/operador`          | Operador, Supervisor, Administrador       |
| `/supervisor`        | Supervisor, Administrador                 |
| `/admin/*`           | Administrador                             |

**Importante:** esta protección de rutas es solo de experiencia de usuario
(UX). La autorización real ocurre siempre en el backend (RNF02, ES2 §7.1):
si alguien manipula el frontend para forzar el acceso a una vista, la API
igual rechazará las solicitudes con HTTP 403.

## 7. Usuarios de demostración

Los mismos usuarios sembrados por `backend/src/seed.py`:

| Usuario       | Contraseña | Rol            |
|---------------|-----------|----------------|
| `admin`       | `1234`    | Administrador  |
| `supervisor1` | `1234`    | Supervisor     |
| `operador1`   | `1234`    | Operador       |

## 8. Estado de este incremento

Verificado end-to-end contra el backend real (no mockeado): login,
dashboard y consulta de última inspección responden con exactamente los
campos que estas pantallas consumen. Pendiente para el siguiente
incremento: pruebas automatizadas de frontend (React Testing Library) y
ajuste de estilos de accesibilidad (RNF06).
