/** Utilidades de accesibilidad compartidas por las pantallas. */

/** Propiedades para una fila de tabla que abre un detalle: recibe foco con Tab y se activa con clic, Enter o Espacio (WCAG 2.1.1). */
export function propsFilaActivable(alActivar, nombre) {
  return {
    tabIndex: 0,
    "aria-label": nombre,
    style: { cursor: "pointer" },
    onClick: alActivar,
    onKeyDown: (e) => {
      if (e.target !== e.currentTarget) return; // no interceptar las teclas de controles internos de la fila
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); alActivar(); }
    },
  };
}
