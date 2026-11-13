/**
 * Cliente HTTP centralizado (arquitectura API-first). Adjunta el JWT guardado
 * en sessionStorage y cierra la sesión si el backend responde 401.
 */
import axios from "axios";

/** URL base de la API; se configura con VITE_API_URL (ver .env.example). */
export const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
/** Claves de sessionStorage donde se guarda la sesión del usuario. */
export const CLAVES_SESION = ["aza_token", "aza_rol", "aza_username"];

/** Instancia de Axios con la URL base y un tiempo máximo de espera de 15 s. */
const api = axios.create({ baseURL: BASE_URL, timeout: 15000 });

// Antes de cada petición: adjunta el JWT como cabecera Authorization.
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("aza_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Tras cada respuesta: ante un 401 (fuera del login) borra la sesión y vuelve a /login.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const esLogin = error.config?.url?.includes("/auth/login");
    if (error.response?.status === 401 && !esLogin) {
      CLAVES_SESION.forEach((k) => sessionStorage.removeItem(k));
      if (window.location.pathname !== "/login") window.location.assign("/login");
    }
    return Promise.reject(error);
  }
);

export default api;
