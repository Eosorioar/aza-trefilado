import { useEffect } from "react";

/** Tiempo de inactividad que cierra la sesión: 15 minutos (política P13). */
export const INACTIVIDAD_MS = 15 * 60 * 1000;

/** Cierra la sesión tras un periodo sin actividad (política de sesión). */
export function useCierrePorInactividad(activo, alExpirar, limite = INACTIVIDAD_MS) {
  useEffect(() => {
    if (!activo) return undefined;
    let timer = setTimeout(alExpirar, limite);
    const reiniciar = () => {
      clearTimeout(timer);
      timer = setTimeout(alExpirar, limite);
    };
    const eventos = ["mousemove", "keydown", "click", "touchstart"];
    eventos.forEach((e) => window.addEventListener(e, reiniciar));
    return () => {
      clearTimeout(timer);
      eventos.forEach((e) => window.removeEventListener(e, reiniciar));
    };
  }, [activo, alExpirar, limite]);
}
