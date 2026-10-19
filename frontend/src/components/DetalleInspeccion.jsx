import { useEffect, useState } from "react";
import api from "../services/api";
import { Modal, EstadoBadge, Alert } from "./ui";
import { formatearFecha, formatearAngulo, mensajeError } from "../utils/format";

/** Detalle de una barra: datos, metricas.json crudo (no estructurado) y evidencia. */
export default function DetalleInspeccion({ id, onClose }) {
  const [detalle, setDetalle] = useState(null);
  const [imagen, setImagen] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let urlObjeto = null;
    let cancelado = false;
    void (async () => {
      try {
        const { data } = await api.get(`/inspecciones/${id}`);
        if (cancelado) return;
        setDetalle(data);
        if (data.tiene_evidencia) {
          const resp = await api.get(`/inspecciones/${id}/evidencia`, { responseType: "blob" });
          urlObjeto = URL.createObjectURL(resp.data);
          if (!cancelado) setImagen(urlObjeto);
        }
      } catch (e) {
        if (!cancelado) setError(mensajeError(e));
      }
    })();
    return () => {
      cancelado = true;
      if (urlObjeto) URL.revokeObjectURL(urlObjeto);
    };
  }, [id]);

  return (
    <Modal title={detalle ? detalle.nombre_carpeta : "Detalle de inspección"} onClose={onClose}>
      <Alert>{error}</Alert>
      {!detalle && !error && <p className="muted">Cargando…</p>}
      {detalle && (
        <>
          <dl className="props">
            <dt>Estado</dt><dd><EstadoBadge estado={detalle.estado} /></dd>
            <dt>Ángulo de salida</dt><dd>{formatearAngulo(detalle.angulo)}</dd>
            <dt>Lote / Batch</dt><dd>{detalle.codigo_lote} · batch {detalle.numero_batch}</dd>
            <dt>Receta</dt><dd>{detalle.nombre_receta || "Sin receta"}</dd>
            <dt>Fecha y hora</dt><dd>{formatearFecha(detalle.fecha_hora)}</dd>
            <dt>Confianza ángulo</dt><dd>{detalle.confianza_angulo ?? "—"}</dd>
          </dl>
          {imagen && (
            <>
              <h3>Evidencia (simulada)</h3>
              <img className="evidence" src={imagen} alt={`Resultado del análisis de ${detalle.nombre_carpeta}`} />
            </>
          )}
          <h3>metricas.json (dato no estructurado)</h3>
          <pre className="json">{JSON.stringify(detalle.metricas_json, null, 2)}</pre>
        </>
      )}
    </Modal>
  );
}
