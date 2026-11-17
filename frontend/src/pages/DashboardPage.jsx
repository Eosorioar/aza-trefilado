/** Dashboard de KPIs (HU05/RF06) para Supervisor, Gerencia y Administrador. */
import { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../services/api";
import { Alert, EmptyState, Field, KpiCard, PageHeader } from "../components/ui";
import { descargarBlob, mensajeError } from "../utils/format";

/** Dashboard de KPI (UC-13 a UC-15) con filtro por rango de fechas y exportación a CSV (UC-16). */
export default function DashboardPage() {
  const [datos, setDatos] = useState(null);
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");
  const [error, setError] = useState("");

  const rango = useCallback(() => {
    const p = {};
    if (desde) p.fecha_desde = `${desde}T00:00:00`;
    if (hasta) p.fecha_hasta = `${hasta}T23:59:59`;
    return p;
  }, [desde, hasta]);

  const rangoInvertido = Boolean(desde && hasta && desde > hasta);

  const cargar = useCallback(async () => {
    if (rangoInvertido) {
      setError("La fecha de inicio no puede ser posterior a la de fin.");
      return;
    }
    try {
      const { data } = await api.get("/reportes/dashboard", { params: rango() });
      setDatos(data);
      setError("");
    } catch (e) {
      setError(mensajeError(e));
    }
  }, [rango, rangoInvertido]);

  useEffect(() => { void cargar(); }, [cargar]);

  async function exportar() {
    if (rangoInvertido) {
      setError("La fecha de inicio no puede ser posterior a la de fin.");
      return;
    }
    try {
      const resp = await api.get("/reportes/export", { params: rango(), responseType: "blob" });
      descargarBlob(resp.data, "inspecciones_export.csv");
    } catch (e) {
      setError(mensajeError(e));
    }
  }

  return (
    <>
      <PageHeader title="Dashboard de calidad" subtitle="Indicadores del proceso de trefilado">
        <button className="btn btn--secondary" onClick={exportar}>Exportar CSV</button>
      </PageHeader>
      <div className="card">
        <div className="filters">
          <Field label="Desde" id="f-desde"><input id="f-desde" type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></Field>
          <Field label="Hasta" id="f-hasta"><input id="f-hasta" type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} /></Field>
        </div>
      </div>
      <Alert>{error}</Alert>
      {datos && (
        <>
          <div className="kpi-grid">
            <KpiCard label="Inspecciones" value={datos.total_inspecciones} />
            <KpiCard label="Aprobadas" value={datos.total_aprobados} tone="ok" hint={`${datos.tasa_aprobacion}%`} />
            <KpiCard label="Rechazadas" value={datos.total_rechazados} tone="bad" hint={`${datos.tasa_rechazo}%`} />
            <KpiCard label="Sin receta" value={datos.total_sin_receta} tone="warn" />
            <KpiCard label="Batches" value={datos.total_batches} />
            <KpiCard label="Alarmas pendientes" value={datos.alarmas_pendientes} tone={datos.alarmas_pendientes ? "bad" : undefined} hint={`${datos.total_alarmas} en total`} />
          </div>
          <div className="grid-2">
            <section className="card" aria-labelledby="h-tend">
              <h2 id="h-tend">Ángulo promedio por día</h2>
              {datos.tendencia_angulo.length === 0 ? <EmptyState /> : (
                <div style={{ width: "100%", height: 240 }}>
                  <ResponsiveContainer>
                    <LineChart data={datos.tendencia_angulo}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="fecha" fontSize={12} />
                      <YAxis fontSize={12} unit="°" />
                      <Tooltip />
                      <Line isAnimationActive={false} type="monotone" dataKey="angulo_promedio" stroke="#2e5395" strokeWidth={2} name="Ángulo prom." />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>
            <section className="card" aria-labelledby="h-prod">
              <h2 id="h-prod">Inspecciones por receta</h2>
              {datos.produccion_por_receta.length === 0 ? <EmptyState /> : (
                <div style={{ width: "100%", height: 240 }}>
                  <ResponsiveContainer>
                    <BarChart data={datos.produccion_por_receta}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="receta" fontSize={12} />
                      <YAxis fontSize={12} allowDecimals={false} />
                      <Tooltip />
                      <Bar isAnimationActive={false} dataKey="total" fill="#2e5395" name="Inspecciones" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </>
  );
}
