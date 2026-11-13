/**
 * Contexto de autenticación. El token vive en sessionStorage (se borra al
 * cerrar la pestaña). Riesgo residual documentado: XSS podría leerlo; se
 * mitiga con CSP, sanitización de React y vencimiento corto del token.
 * El frontend solo decide qué mostrar: el backend valida el rol en cada request.
 */
import { createContext, useContext, useState, useCallback, useMemo } from "react";
import api, { CLAVES_SESION } from "../services/api";

/** Contexto que comparte la sesión (token, rol y usuario) con toda la aplicación. */
const AuthContext = createContext(null);

/** Recupera la sesión guardada en sessionStorage; devuelve null si no existe o no se puede leer. */
function leerSesion() {
  try {
    const token = sessionStorage.getItem("aza_token");
    if (!token) return null;
    return { token, rol: sessionStorage.getItem("aza_rol"), username: sessionStorage.getItem("aza_username") };
  } catch {
    return null;
  }
}

/** Proveedor de sesión: expone el estado ``auth`` y las funciones ``login`` y ``logout``. */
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

/** Hook para leer la sesión; falla si se usa fuera de <AuthProvider>. */
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth debe usarse dentro de <AuthProvider>");
  return ctx;
}
