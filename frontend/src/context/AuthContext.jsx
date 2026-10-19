/**
 * Contexto de autenticación. El token vive en sessionStorage (se borra al
 * cerrar la pestaña). Riesgo residual documentado: XSS podría leerlo; se
 * mitiga con CSP, sanitización de React y vencimiento corto del token.
 * El frontend solo decide qué mostrar: el backend valida el rol en cada request.
 */
import { createContext, useContext, useState, useCallback, useMemo } from "react";
import api, { CLAVES_SESION } from "../services/api";

const AuthContext = createContext(null);

function leerSesion() {
  try {
    const token = sessionStorage.getItem("aza_token");
    if (!token) return null;
    return { token, rol: sessionStorage.getItem("aza_rol"), username: sessionStorage.getItem("aza_username") };
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [auth, setAuth] = useState(leerSesion);

  const login = useCallback(async (username, password) => {
    const form = new URLSearchParams({ username, password });
    const { data } = await api.post("/auth/login", form, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
    sessionStorage.setItem("aza_token", data.access_token);
    sessionStorage.setItem("aza_rol", data.rol);
    sessionStorage.setItem("aza_username", data.username);
    setAuth({ token: data.access_token, rol: data.rol, username: data.username });
    return data.rol;
  }, []);

  const logout = useCallback(() => {
    CLAVES_SESION.forEach((k) => sessionStorage.removeItem(k));
    setAuth(null);
  }, []);

  const value = useMemo(() => ({ auth, login, logout }), [auth, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth debe usarse dentro de <AuthProvider>");
  return ctx;
}
