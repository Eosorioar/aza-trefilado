import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import Layout from "./components/Layout";
import { HOME_BY_ROLE, ROL } from "./utils/format";

import LoginPage from "./pages/LoginPage";
import MonitorPage from "./pages/MonitorPage";
import DashboardPage from "./pages/DashboardPage";
import HistorialPage from "./pages/HistorialPage";
import TrazabilidadPage from "./pages/TrazabilidadPage";
import AlarmasPage from "./pages/AlarmasPage";
import CuentaPage from "./pages/CuentaPage";
import { UsuariosPage, RecetasPage, ConfiguracionPage, AuditoriaPage } from "./pages/AdminPages";

const { OPERADOR, SUPERVISOR, GERENCIA, ADMIN } = ROL;

/** Envía al usuario a su pantalla de inicio según el rol, o a /login si no hay sesión. */
function HomeRedirect() {
  const { auth } = useAuth();
  if (!auth) return <Navigate to="/login" replace />;
  return <Navigate to={HOME_BY_ROLE[auth.rol] || "/login"} replace />;
}

/** Envuelve un elemento en la ruta protegida para los roles indicados. */
const protegida = (roles, el) => <ProtectedRoute allowedRoles={roles}>{el}</ProtectedRoute>;

/** Tabla de rutas: cada pantalla declara los roles que pueden verla (el backend vuelve a validarlo). */
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<HomeRedirect />} />
      <Route element={protegida(null, <Layout />)}>
        <Route path="/monitor" element={protegida([OPERADOR, SUPERVISOR, ADMIN], <MonitorPage />)} />
        <Route path="/dashboard" element={protegida([SUPERVISOR, GERENCIA, ADMIN], <DashboardPage />)} />
        <Route path="/historial" element={protegida([SUPERVISOR, GERENCIA, ADMIN], <HistorialPage />)} />
        <Route path="/trazabilidad" element={protegida([SUPERVISOR, GERENCIA, ADMIN], <TrazabilidadPage />)} />
        <Route path="/alarmas" element={<AlarmasPage />} />
        <Route path="/cuenta" element={<CuentaPage />} />
        <Route path="/admin/usuarios" element={protegida([ADMIN], <UsuariosPage />)} />
        <Route path="/admin/recetas" element={protegida([ADMIN], <RecetasPage />)} />
        <Route path="/admin/configuracion" element={protegida([ADMIN], <ConfiguracionPage />)} />
        <Route path="/admin/auditoria" element={protegida([ADMIN], <AuditoriaPage />)} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

/** Raíz de la aplicación: proveedor de sesión y enrutador. */
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
