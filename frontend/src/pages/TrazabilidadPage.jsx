/** Trazabilidad Lote (día) → Batch (corrida) → Inspección (barra) (HU08). */
import { useEffect, useState } from "react";
import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import { Alert, EmptyState, EstadoBadge, Field, KpiCard, PageHeader } from "../components/ui";
import DetalleInspeccion from "../components/DetalleInspeccion";
import { formatearAngulo, formatearFecha, mensajeError, ROL } from "../utils/format";

/** Trazabilidad de un lote hasta cada inspección (UC-11) y asignación de la receta del día (UC-12). */
export default function TrazabilidadPage() {
  const { auth } = useAuth();
  const [lotes, setLotes] = useState([]);
  const [recetas, setRecetas] = useState([]);
  const [idLote, setIdLote] = useState("");
  const [traza, setTraza] = useState(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");
  const [detalleId, setDetalleId] = useState(null);
  const puedeAsignar = [ROL.SUPERVISOR, ROL.ADMIN].includes(auth.rol);

  useEffect(() => {
    Promise.all([api.get("/lotes"), api.get("/recetas")])
      .then(([l, r]) => { setLotes(l.data); setRecetas(r.data); })
      .catch((e) => setError(mensajeError(e)));
  }, []);

  async function cargar(id) {
    setIdLote(id);
    setTraza(null);
    setAviso("");
    if (!id) return;
    try {
      const { data } = await api.get(`/lotes/${id}/trazabilidad`);
      setTraza(data);
      setError("");
    } catch (e) {
      setError(mensajeError(e));
    }
  }

  async function asignarReceta(e) {
    const selector = e.target;
    const id_receta = Number(selector.value);
    if (!id_receta) return;
    // Mejora de usabilidad (pruebas ES2): evita cambios accidentales de la receta del día.
    const receta = recetas.find((r) => r.id_receta === id_receta);
    const lote = lotes.find((l) => String(l.id_lote) === String(idLote));
    const mensaje = `¿Asignar la receta ${receta?.nombre_receta ?? ""} al lote ${lote?.codigo_lote ?? ""}? Aplica a las próximas inspecciones.`;
    if (!window.confirm(mensaje)) {
      selector.value = "";
      return;
    }
    try {
      await api.put(`/lotes/${idLote}/receta`, { id_receta });
      await cargar(idLote);
      setAviso("Receta del día actualizada. Aplica a las próximas inspecciones.");
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  return (
    <>
      <PageHeader title="Trazabilidad de lotes" subtitle="Un lote es un día de producción; un batch, una corrida continua de barras" />
      <Alert>{error}</Alert>
      <Alert kind="ok">{aviso}</Alert>
      <div className="card">
        <Field label="Lote (día de producción)" id="sel-lote">
          <select id="sel-lote" value={idLote} onChange={(e) => cargar(e.target.value)}>
            <option value="">Seleccione un lote…</option>
            {lotes.map((l) => <option key={l.id_lote} value={l.id_lote}>{l.codigo_lote}</option>)}
          </select>
        </Field>
      </div>
      {!traza && !idLote && <EmptyState>Seleccione un lote para ver su trazabilidad.</EmptyState>}
      {traza && (
        <>
          <div className="kpi-grid">
            <KpiCard label="Batches" value={traza.total_batches} />
            <KpiCard label="Inspecciones" value={traza.total_inspecciones} />
            <KpiCard label="Aprobadas" value={traza.total_aprobadas} tone="ok" />
            <KpiCard label="Rechazadas" value={traza.total_rechazadas} tone="bad" />
            <KpiCard label="% aprobación" value={traza.porcentaje_aprobacion ?? "—"} />
            <KpiCard label="Receta del día" value={traza.receta || "Sin receta"} tone={traza.receta ? undefined : "warn"} />
          </div>
          {puedeAsignar && (
            <div className="card">
              <Field label="Asignar receta del día" id="asig-receta" hint="Una línea de producción = una receta por día">
                <select id="asig-receta" defaultValue="" onChange={asignarReceta}>
                  <option value="">Seleccione…</option>
                  {recetas.map((r) => <option key={r.id_receta} value={r.id_receta}>{r.nombre_receta} ({r.espesor_mm} mm)</option>)}
                </select>
              </Field>
            </div>
          )}
          {traza.batches.map((b) => (
            <details className="batch" key={b.id_batch} open={traza.batches.length === 1}>
              <summary>
                <span>Batch {b.numero_batch}</span>
                <span className="muted">{formatearFecha(b.fecha_inicio)} → {formatearFecha(b.fecha_fin)}</span>
                <span className="badge badge--info">{b.total} barras</span>
                {b.rechazadas > 0 && <span className="badge badge--rechazado">{b.rechazadas} rechazadas</span>}
              </summary>
              <div className="batch__body table-wrap">
                <table className="data stack">
                  <thead><tr><th>Carpeta Trigger</th><th>Hora</th><th>Ángulo</th><th>Estado</th></tr></thead>
                  <tbody>
                    {b.inspecciones.map((i) => (
                      <tr key={i.id_inspeccion} onClick={() => setDetalleId(i.id_inspeccion)} style={{ cursor: "pointer" }}>
                        <td data-label="Carpeta">{i.nombre_carpeta}</td>
                        <td data-label="Hora">{formatearFecha(i.fecha_hora)}</td>
                        <td data-label="Ángulo">{formatearAngulo(i.angulo)}</td>
                        <td data-label="Estado"><EstadoBadge estado={i.estado} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          ))}
        </>
      )}
      {detalleId && <DetalleInspeccion id={detalleId} onClose={() => setDetalleId(null)} />}
    </>
  );
}
