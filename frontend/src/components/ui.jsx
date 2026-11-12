/** Componentes de interfaz reutilizables (guía de estilo v2). */
import { useEffect, useRef } from "react";
import { claseEstado, formatearFecha } from "../utils/format";

/** Etiqueta de color con el estado de una inspección (APROBADO, RECHAZADO o SIN RECETA). */
export function EstadoBadge({ estado }) {
  return <span className={`badge badge--${claseEstado(estado)}`}>{estado || "—"}</span>;
}

/** Tarjeta de indicador con valor, nombre y una ayuda opcional. */
export function KpiCard({ label, value, hint, tone }) {
  return (
    <div className={`kpi ${tone ? `kpi--${tone}` : ""}`}>
      <div className="kpi__value">{value}</div>
      <div className="kpi__label">{label}</div>
      {hint && <div className="kpi__hint">{hint}</div>}
    </div>
  );
}

/** Encabezado de pantalla con título, subtítulo y acciones opcionales. */
export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="muted">{subtitle}</p>}
      </div>
      {children && <div className="page-header__actions">{children}</div>}
    </div>
  );
}

/** Mensaje de error o de estado; no muestra nada si no hay contenido. */
export function Alert({ kind = "error", children }) {
  if (!children) return null;
  return (
    <div className={`alert alert--${kind}`} role={kind === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}

/** Campo de formulario con su etiqueta enlazada al control y una ayuda opcional. */
export function Field({ label, id, children, hint }) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children}
      {hint && <small className="muted">{hint}</small>}
    </div>
  );
}

/** Mensaje cuando una lista no tiene datos. */
export function EmptyState({ children = "Sin datos para mostrar." }) {
  return <div className="empty">{children}</div>;
}

/** Botones Anterior y Siguiente para recorrer listas por páginas. */
export function Pagination({ offset, limit, count, onChange }) {
  const pagina = Math.floor(offset / limit) + 1;
  return (
    <nav className="pagination" aria-label="Paginación">
      <button className="btn btn--secondary" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>
        ← Anterior
      </button>
      <span className="muted">Página {pagina}</span>
      <button className="btn btn--secondary" disabled={count < limit} onClick={() => onChange(offset + limit)}>
        Siguiente →
      </button>
    </nav>
  );
}

/** Modal accesible: role=dialog, cierra con Escape y devuelve el foco. */
export function Modal({ title, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const previo = document.activeElement;
    ref.current?.focus();
    const alTeclear = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", alTeclear);
    return () => {
      document.removeEventListener("keydown", alTeclear);
      previo?.focus?.();
    };
  }, [onClose]);
  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={ref} onClick={(e) => e.stopPropagation()}>
        <div className="modal__head">
          <h2>{title}</h2>
          <button className="btn btn--ghost" onClick={onClose} aria-label="Cerrar">✕</button>
        </div>
        {children}
      </div>
    </div>
  );
}

/** Franja con las alarmas pendientes (muestra las 3 primeras) y el botón para reconocerlas. */
export function AlarmBanner({ alarmas, onReconocer, puedeReconocer = true }) {
  if (!alarmas?.length) return null;
  return (
    <section className="alarm-banner" role="alert" aria-label="Alarmas pendientes">
      <strong>⚑ {alarmas.length} alarma{alarmas.length > 1 ? "s" : ""} pendiente{alarmas.length > 1 ? "s" : ""}</strong>
      <ul>
        {alarmas.slice(0, 3).map((a) => (
          <li key={a.id_alarma}>
            <span>{a.descripcion} <span className="muted">({formatearFecha(a.fecha_hora)})</span></span>
            {puedeReconocer && (
              <button className="btn btn--danger-outline" onClick={() => onReconocer(a)}>Reconocer</button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
