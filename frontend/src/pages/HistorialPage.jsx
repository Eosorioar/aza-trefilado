/** Consulta histórica con filtros y paginación (HU06/RF05). */
import { useCallback, useEffect, useState } from "react";
import api from "../services/api";
import { Alert, EmptyState, EstadoBadge, Field, PageHeader, Pagination } from "../components/ui";
import DetalleInspeccion from "../components/DetalleInspeccion";
import { formatearAngulo, formatearFecha, mensajeError } from "../utils/format";
import { propsFilaActivable } from "../utils/accesibilidad";

/** Filas por página del historial. */
const LIMITE = 20;
/** Estado inicial de los filtros. */
const VACIO = { fecha_desde: "", fecha_hasta: "", codigo_lote: "", estado: "", nombre_receta: "" };

/** Historial de inspecciones con filtros, paginación y detalle (UC-09 y UC-10). */
export default function HistorialPage() {
  const [filtros, setFiltros] = useState(VACIO);
  const [aplicados, setAplicados] = useState(VACIO);
  const [offset, setOffset] = useState(0);
  const [filas, setFilas] = useState([]);
  const [recetas, setRecetas] = useState([]);
  const [error, setError] = useState("");
  const [detalleId, setDetalleId] = useState(null);

  useEffect(() => {
    api.get("/recetas").then((r) => setRecetas(r.data)).catch(() => setRecetas([]));
  }, []);

  const cargar = useCallback(async () => {
    const params = { limit: LIMITE, offset };
    Object.entries(aplicados).forEach(([k, v]) => {
      if (!v) return;
      params[k] = k === "fecha_desde" ? `${v}T00:00:00` : k === "fecha_hasta" ? `${v}T23:59:59` : v;
    });
    try {
      const { data } = await api.get("/inspecciones", { params });
      setFilas(data);
      setError("");
    } catch (e) {
      setError(mensajeError(e));
    }
  }, [aplicados, offset]);

  useEffect(() => { void cargar(); }, [cargar]);

  const cambiar = (campo) => (e) => setFiltros((f) => ({ ...f, [campo]: e.target.value }));
  function buscar(e) {
    e.preventDefault();
    if (filtros.fecha_desde && filtros.fecha_hasta && filtros.fecha_desde > filtros.fecha_hasta) {
      setError("La fecha de inicio no puede ser posterior a la de fin.");
      return;
    }
    setOffset(0);
    setAplicados(filtros);
  }

  return (
    <>
      <PageHeader title="Historial de inspecciones" subtitle="Filtre por fecha, lote, receta o estado" />
      <form className="card" onSubmit={buscar}>
        <div className="filters">
          <Field label="Desde" id="h-desde"><input id="h-desde" type="date" value={filtros.fecha_desde} onChange={cambiar("fecha_desde")} /></Field>
          <Field label="Hasta" id="h-hasta"><input id="h-hasta" type="date" value={filtros.fecha_hasta} onChange={cambiar("fecha_hasta")} /></Field>
          <Field label="Lote" id="h-lote"><input id="h-lote" placeholder="L-20261014" value={filtros.codigo_lote} onChange={cambiar("codigo_lote")} /></Field>
          <Field label="Receta" id="h-receta">
            <select id="h-receta" value={filtros.nombre_receta} onChange={cambiar("nombre_receta")}>
              <option value="">Todas</option>
              {recetas.map((r) => <option key={r.id_receta} value={r.nombre_receta}>{r.nombre_receta}</option>)}
            </select>
          </Field>
          <Field label="Estado" id="h-estado">
            <select id="h-estado" value={filtros.estado} onChange={cambiar("estado")}>
              <option value="">Todos</option>
              <option>APROBADO</option><option>RECHAZADO</option><option>SIN RECETA</option>
            </select>
          </Field>
          <button type="submit" className="btn btn--primary">Buscar</button>
        </div>
      </form>
      <Alert>{error}</Alert>
      <div className="card card--flush">
        {filas.length === 0 ? <EmptyState>No hay inspecciones con esos filtros.</EmptyState> : (
          <div className="table-wrap">
            <table className="data stack">
              <thead><tr><th>Fecha</th><th>Lote</th><th>Batch</th><th>Trigger</th><th>Receta</th><th>Ángulo</th><th>Estado</th></tr></thead>
              <tbody>
                {filas.map((i) => (
                  <tr key={i.id_inspeccion} {...propsFilaActivable(() => setDetalleId(i.id_inspeccion), `Ver detalle de la inspección ${i.numero_trigger}`)}>
                    <td data-label="Fecha">{formatearFecha(i.fecha_hora)}</td>
                    <td data-label="Lote">{i.codigo_lote}</td>
                    <td data-label="Batch">{i.numero_batch}</td>
                    <td data-label="Trigger">{i.numero_trigger}</td>
                    <td data-label="Receta">{i.nombre_receta || "—"}</td>
                    <td data-label="Ángulo">{formatearAngulo(i.angulo)}</td>
                    <td data-label="Estado"><EstadoBadge estado={i.estado} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination offset={offset} limit={LIMITE} count={filas.length} onChange={setOffset} />
      </div>
      {detalleId && <DetalleInspeccion id={detalleId} onClose={() => setDetalleId(null)} />}
    </>
  );
}
