/** Utilidades puras (fáciles de probar) compartidas por las pantallas. */

/** Nombres de los cuatro roles, iguales a los que valida el backend. */
export const ROL = {
  OPERADOR: "Operador",
  SUPERVISOR: "Supervisor",
  GERENCIA: "Gerencia",
  ADMIN: "Administrador",
};

/** Pantalla de inicio de cada rol. */
export const HOME_BY_ROLE = {
  [ROL.OPERADOR]: "/monitor",
  [ROL.SUPERVISOR]: "/dashboard",
  [ROL.GERENCIA]: "/dashboard",
  [ROL.ADMIN]: "/dashboard",
};

// Conjuntos de roles reutilizados por el menú: todos y solo analítica (Supervisor, Gerencia y Administrador).
const TODOS = Object.values(ROL);
const ANALITICA = [ROL.SUPERVISOR, ROL.GERENCIA, ROL.ADMIN];

/** Menú único; cada entrada declara qué roles la ven (el backend igual valida). */
export const NAV_ITEMS = [
  { to: "/monitor", label: "Monitor", icon: "◉", roles: [ROL.OPERADOR, ROL.SUPERVISOR, ROL.ADMIN] },
  { to: "/dashboard", label: "Dashboard", icon: "▦", roles: ANALITICA },
  { to: "/historial", label: "Historial", icon: "☰", roles: ANALITICA },
  { to: "/trazabilidad", label: "Trazabilidad", icon: "⛓", roles: ANALITICA },
  { to: "/alarmas", label: "Alarmas", icon: "⚑", roles: TODOS },
  { to: "/admin/usuarios", label: "Usuarios", icon: "☺", roles: [ROL.ADMIN] },
  { to: "/admin/recetas", label: "Recetas", icon: "⚙", roles: [ROL.ADMIN] },
  { to: "/admin/configuracion", label: "Config. alarma", icon: "⚐", roles: [ROL.ADMIN] },
  { to: "/admin/auditoria", label: "Auditoría", icon: "✎", roles: [ROL.ADMIN] },
  { to: "/cuenta", label: "Mi cuenta", icon: "👤", roles: TODOS },
];

/** Devuelve las entradas del menú que puede ver un rol. */
export function navParaRol(rol) {
  return NAV_ITEMS.filter((item) => item.roles.includes(rol));
}

/** "SIN RECETA" -> "sin-receta" para usarlo como modificador CSS. */
export function claseEstado(estado) {
  return String(estado || "").trim().toLowerCase().replace(/\s+/g, "-");
}

/** Formatea una fecha ISO con el formato local de Chile (día, mes, año y hora con segundos); "—" si no es válida. */
export function formatearFecha(iso) {
  if (!iso) return "—";
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return "—";
  return fecha.toLocaleString("es-CL", {
    day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false,
  });
}

/** Muestra un ángulo con un decimal y el símbolo de grado; "—" si no es un número. */
export function formatearAngulo(valor) {
  return typeof valor === "number" ? `${valor.toFixed(1)}°` : "—";
}

/** Extrae un mensaje legible de un error de Axios/FastAPI. */
export function mensajeError(error, porDefecto = "Ocurrió un error. Intente nuevamente.") {
  const detalle = error?.response?.data?.detail;
  if (typeof detalle === "string") return detalle;
  if (Array.isArray(detalle) && detalle.length) return detalle.map((d) => d.msg).join(" ");
  if (error?.response?.status === 429) return "Demasiados intentos. Espere un momento.";
  if (!error?.response) return "No hay conexión con el servidor.";
  return porDefecto;
}

/** Fortaleza visual de contraseña (solo orientativa; la política real está en el servidor). */
export function evaluarPassword(password) {
  if (!password) return { nivel: 0, texto: "" };
  if (password.length < 8) return { nivel: 1, texto: "Muy corta (mínimo 8 caracteres)" };
  if (password.length < 12) return { nivel: 2, texto: "Aceptable" };
  return { nivel: 3, texto: "Fuerte" };
}

/** Descarga en el navegador un archivo recibido como Blob (por ejemplo, el CSV exportado). */
export function descargarBlob(blob, nombre) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = nombre;
  a.click();
  URL.revokeObjectURL(url);
}
