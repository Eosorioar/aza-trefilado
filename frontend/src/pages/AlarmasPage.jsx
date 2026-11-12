/** Registro de alarmas (solo registro; el sistema no interviene el proceso). */
import { useCallback, useEffect, useState } from "react";
import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import { Alert, EmptyState, PageHeader } from "../components/ui";
import ReconocerModal from "../components/ReconocerModal";
import { formatearAngulo, formatearFecha, mensajeError, ROL } from "../utils/format";

/** Registro de alarmas con filtro de pendientes y acción para reconocerlas (UC-08). */
export default function AlarmasPage() {
  const { auth } = useAuth();
  const [alarmas, setAlarmas] = useState([]);
  const [soloPendientes, setSoloPendientes] = useState(false);
  const [error, setError] = useState("");
  const [aReconocer, setAReconocer] = useState(null);
  const puedeReconocer = auth.rol !== ROL.GERENCIA;

  const cargar = useCallback(async () => {
    try {
      const { data } = await api.get("/alarmas", { params: { solo_pendientes: soloPendientes } });
      setAlarmas(data);
      setError("");
    } catch (e) {
      setError(mensajeError(e));
    }
  }, [soloPendientes]);

  useEffect(() => { void cargar(); }, [cargar]);

  return (
    <>
      <PageHeader title="Alarmas" subtitle="Rachas de rechazos consecutivos dentro de un batch">
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <input type="checkbox" style={{ width: 20, minHeight: 20 }} checked={soloPendientes} onChange={(e) => setSoloPendientes(e.target.checked)} />
          Solo pendientes
        </label>
      </PageHeader>
      <Alert>{error}</Alert>
      <div className="card card--flush">
        {alarmas.length === 0 ? <EmptyState>No hay alarmas registradas.</EmptyState> : (
          <div className="table-wrap">
            <table className="data stack">
              <thead><tr><th>Fecha</th><th>Lote</th><th>Batch</th><th>Ángulo</th><th>Descripción</th><th>Reconocida</th><th /></tr></thead>
              <tbody>
                {alarmas.map((a) => (
                  <tr key={a.id_alarma}>
                    <td data-label="Fecha">{formatearFecha(a.fecha_hora)}</td>
                    <td data-label="Lote">{a.codigo_lote}</td>
                    <td data-label="Batch">{a.numero_batch ?? "—"}</td>
                    <td data-label="Ángulo">{formatearAngulo(a.angulo)}</td>
                    <td data-label="Descripción">{a.descripcion}</td>
                    <td data-label="Reconocida">
                      {a.reconocida_por ? <span className="badge badge--info">{formatearFecha(a.fecha_reconocimiento)}</span> : <span className="badge badge--rechazado">Pendiente</span>}
                    </td>
                    <td>
                      {!a.reconocida_por && puedeReconocer && (
                        <button className="btn btn--danger-outline" onClick={() => setAReconocer(a)}>Reconocer</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      {aReconocer && <ReconocerModal alarma={aReconocer} onClose={() => setAReconocer(null)} onHecho={() => { setAReconocer(null); void cargar(); }} />}
    </>
  );
}
