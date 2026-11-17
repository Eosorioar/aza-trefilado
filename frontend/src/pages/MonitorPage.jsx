/** Vista operativa en tiempo real (HU02–HU04): última barra, alarmas y turno. */
import { useCallback, useEffect, useState } from "react";
import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import { Alert, AlarmBanner, EmptyState, EstadoBadge, PageHeader } from "../components/ui";
import Gauge from "../components/Gauge";
import ReconocerModal from "../components/ReconocerModal";
import DetalleInspeccion from "../components/DetalleInspeccion";
import { formatearAngulo, formatearFecha, ROL } from "../utils/format";
import { propsFilaActivable } from "../utils/accesibilidad";

/** Cada cuántos milisegundos se actualiza el monitor. */
export const REFRESCO_MS = 8000;

/** Monitor del Operador (UC-05, UC-06 y UC-08): última barra, turno y alarmas pendientes. */
export default function MonitorPage() {
  const { auth } = useAuth();
  const [ultima, setUltima] = useState(null);
  const [turno, setTurno] = useState([]);
  const [alarmas, setAlarmas] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [aReconocer, setAReconocer] = useState(null);
  const [detalleId, setDetalleId] = useState(null);

  const cargar = useCallback(async () => {
    try {
      const [u, t, a] = await Promise.all([
        api.get("/inspecciones/ultima"),
        api.get("/inspecciones", { params: { limit: 15 } }),
        api.get("/alarmas", { params: { solo_pendientes: true } }),
      ]);
      setUltima(u.data);
      setTurno(t.data);
      setAlarmas(a.data);
      setError("");
    } catch {
      setError("No se pudo obtener información del servidor.");
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    void cargar();
    const id = setInterval(cargar, REFRESCO_MS);
    return () => clearInterval(id);
  }, [cargar]);

  return (
    <>
      <PageHeader title="Monitor de línea" subtitle="Resultado más reciente y estado del turno (se actualiza cada 8 s)" />
      <Alert>{error}</Alert>
      <AlarmBanner alarmas={alarmas} puedeReconocer={auth.rol !== ROL.GERENCIA} onReconocer={setAReconocer} />

      <section className="card" aria-labelledby="h-ultima">
        <h2 id="h-ultima">Última barra inspeccionada</h2>
        {cargando && <p className="muted">Cargando…</p>}
        {!cargando && !ultima && <EmptyState>Aún no hay inspecciones registradas.</EmptyState>}
        {ultima && (
          <div className="reading">
            <Gauge angulo={ultima.angulo} />
            <div className="reading__meta">
              <div className="reading__angle" data-testid="angulo-ultima">{formatearAngulo(ultima.angulo)}</div>
              <div><EstadoBadge estado={ultima.estado} /></div>
              <div className="chips">
                <span className="chip">Lote {ultima.codigo_lote}</span>
                <span className="chip">Batch {ultima.numero_batch}</span>
                <span className="chip">Receta {ultima.nombre_receta || "—"}</span>
              </div>
              <span className="muted">{ultima.nombre_carpeta} · {formatearFecha(ultima.fecha_hora)}</span>
            </div>
          </div>
        )}
      </section>

      <section className="card card--flush" aria-labelledby="h-turno">
        <div style={{ padding: "24px 24px 0" }}><h2 id="h-turno">Histórico del turno (últimas 8 h)</h2></div>
        {turno.length === 0 ? (
          <EmptyState>Sin inspecciones en el turno actual.</EmptyState>
        ) : (
          <div className="table-wrap">
            <table className="data stack">
              <thead><tr><th>Hora</th><th>Trigger</th><th>Batch</th><th>Ángulo</th><th>Estado</th></tr></thead>
              <tbody>
                {turno.map((i) => (
                  <tr key={i.id_inspeccion} {...propsFilaActivable(() => setDetalleId(i.id_inspeccion), `Ver detalle de la inspección ${i.numero_trigger}`)}>
                    <td data-label="Hora">{formatearFecha(i.fecha_hora)}</td>
                    <td data-label="Trigger">{i.numero_trigger}</td>
                    <td data-label="Batch">{i.numero_batch}</td>
                    <td data-label="Ángulo">{formatearAngulo(i.angulo)}</td>
                    <td data-label="Estado"><EstadoBadge estado={i.estado} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {aReconocer && (
        <ReconocerModal alarma={aReconocer} onClose={() => setAReconocer(null)} onHecho={() => { setAReconocer(null); void cargar(); }} />
      )}
      {detalleId && <DetalleInspeccion id={detalleId} onClose={() => setDetalleId(null)} />}
    </>
  );
}
