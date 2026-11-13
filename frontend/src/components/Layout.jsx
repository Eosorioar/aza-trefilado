import { useEffect, useState, useCallback } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { navParaRol } from "../utils/format";
import { useCierrePorInactividad } from "../hooks/useCierrePorInactividad";

/** Estructura común de las pantallas: menú por rol, encabezado, cierre de sesión y cierre por inactividad. */
export default function Layout() {
  const { auth, logout } = useAuth();
  const [abierto, setAbierto] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => setAbierto(false), [location.pathname]);

  const cerrarSesion = useCallback(() => {
    logout();
    void navigate("/login", { replace: true });
  }, [logout, navigate]);

  useCierrePorInactividad(Boolean(auth), cerrarSesion);

  const items = navParaRol(auth?.rol);

  return (
    <div className="app">
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <header className="topbar">
        <button className="menu-toggle" aria-label="Abrir menú" aria-expanded={abierto} onClick={() => setAbierto((v) => !v)}>
          ☰
        </button>
        <span className="topbar__brand">AZA · Trefilado</span>
        <span className="topbar__user">{auth?.username}</span>
        <span className="role-pill">{auth?.rol}</span>
        <button className="btn" onClick={cerrarSesion}>Salir</button>
      </header>
      <div className="shell">
        {abierto && <div className="scrim" role="presentation" onClick={() => setAbierto(false)} />}
        <nav className={`sidebar ${abierto ? "is-open" : ""}`} aria-label="Navegación principal">
          {items.map((item) => (
            <NavLink key={item.to} to={item.to} onClick={() => setAbierto(false)} className={({ isActive }) => (isActive ? "active" : "")}>
              <span className="sidebar__icon" aria-hidden="true">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <main id="contenido" className="main" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
