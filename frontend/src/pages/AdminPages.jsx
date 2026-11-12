/** Pantallas del Administrador: usuarios, recetas, configuración de alarma y auditoría. */
import { useCallback, useEffect, useState } from "react";
import api from "../services/api";
import { Alert, EmptyState, Field, PageHeader } from "../components/ui";
import { evaluarPassword, formatearFecha, mensajeError } from "../utils/format";

/** Roles que el Administrador puede asignar. */
const ROLES = ["Operador", "Supervisor", "Gerencia", "Administrador"];

/** Hook que carga una lista desde la API y expone los datos, el error y una función para recargar. */
function useLista(url, params) {
  const [datos, setDatos] = useState([]);
  const [error, setError] = useState("");
  const cargar = useCallback(async () => {
    try {
      const { data } = await api.get(url, { params });
      setDatos(data);
      setError("");
    } catch (e) {
      setError(mensajeError(e));
    }
  }, [url, params]);
  useEffect(() => { void cargar(); }, [cargar]);
  return { datos, error, setError, cargar };
}

/** Gestión de usuarios: alta, cambio de rol, activación y restablecimiento de clave (UC-17 y UC-18). */
export function UsuariosPage() {
  const { datos, error, setError, cargar } = useLista("/usuarios");
  const [form, setForm] = useState({ username: "", password: "", rol: "Operador" });
  const [aviso, setAviso] = useState("");
  const fuerza = evaluarPassword(form.password);

  async function crear(e) {
    e.preventDefault();
    setAviso("");
    try {
      await api.post("/usuarios", form);
      setForm({ username: "", password: "", rol: "Operador" });
      setAviso("Usuario creado.");
      void cargar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  async function cambiar(id, cambios) {
    try {
      await api.patch(`/usuarios/${id}`, cambios);
      void cargar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  return (
    <>
      <PageHeader title="Usuarios" subtitle="Alta, roles y estado de cuentas" />
      <Alert>{error}</Alert>
      <Alert kind="ok">{aviso}</Alert>
      <form className="card" onSubmit={crear}>
        <h2>Nuevo usuario</h2>
        <div className="form-row">
          <Field label="Usuario" id="u-nombre" hint="3–50 caracteres: letras, números, . _ -">
            <input id="u-nombre" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required />
          </Field>
          <Field label="Contraseña inicial" id="u-pass" hint={fuerza.texto || "Mínimo 8 caracteres"}>
            <input id="u-pass" type="password" autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
          </Field>
          <Field label="Rol" id="u-rol">
            <select id="u-rol" value={form.rol} onChange={(e) => setForm({ ...form, rol: e.target.value })}>
              {ROLES.map((r) => <option key={r}>{r}</option>)}
            </select>
          </Field>
          <div className="field"><button type="submit" className="btn btn--primary">Crear</button></div>
        </div>
      </form>
      <div className="card card--flush">
        <div className="table-wrap">
          <table className="data stack">
            <thead><tr><th>Usuario</th><th>Rol</th><th>Estado</th><th>Creado</th><th>Acciones</th></tr></thead>
            <tbody>
              {datos.map((u) => (
                <tr key={u.id_usuario}>
                  <td data-label="Usuario">{u.username}</td>
                  <td data-label="Rol">
                    <select aria-label={`Rol de ${u.username}`} value={u.rol} onChange={(e) => cambiar(u.id_usuario, { rol: e.target.value })}>
                      {ROLES.map((r) => <option key={r}>{r}</option>)}
                    </select>
                  </td>
                  <td data-label="Estado"><span className={`badge ${u.activo ? "badge--info" : "badge--rechazado"}`}>{u.activo ? "Activo" : "Inactivo"}</span></td>
                  <td data-label="Creado">{formatearFecha(u.fecha_creacion)}</td>
                  <td data-label="Acciones">
                    <button className="btn btn--secondary" onClick={() => cambiar(u.id_usuario, { activo: !u.activo })}>
                      {u.activo ? "Desactivar" : "Activar"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}

/** Gestión de recetas por espesor de alambrón y sus límites de ángulo (UC-19). */
export function RecetasPage() {
  const { datos, error, setError, cargar } = useLista("/recetas");
  const [form, setForm] = useState({ nombre_receta: "", espesor_mm: 8, limite_min: 0, limite_max: 90 });

  async function crear(e) {
    e.preventDefault();
    try {
      await api.post("/recetas", { ...form, espesor_mm: Number(form.espesor_mm), limite_min: Number(form.limite_min), limite_max: Number(form.limite_max) });
      setForm({ nombre_receta: "", espesor_mm: 8, limite_min: 0, limite_max: 90 });
      void cargar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  async function editar(id, cambios) {
    try {
      await api.patch(`/recetas/${id}`, cambios);
      void cargar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  const num = (campo) => (e) => setForm({ ...form, [campo]: e.target.value });
  return (
    <>
      <PageHeader title="Recetas" subtitle="Espesor y rango de ángulo aceptable por tipo de alambrón" />
      <Alert>{error}</Alert>
      <form className="card" onSubmit={crear}>
        <h2>Nueva receta</h2>
        <div className="form-row">
          <Field label="Nombre" id="r-nombre"><input id="r-nombre" value={form.nombre_receta} onChange={num("nombre_receta")} required /></Field>
          <Field label="Espesor (mm)" id="r-esp"><input id="r-esp" type="number" step="0.5" min="0.5" value={form.espesor_mm} onChange={num("espesor_mm")} required /></Field>
          <Field label="Ángulo mín. (°)" id="r-min"><input id="r-min" type="number" min="0" max="360" value={form.limite_min} onChange={num("limite_min")} required /></Field>
          <Field label="Ángulo máx. (°)" id="r-max"><input id="r-max" type="number" min="0" max="360" value={form.limite_max} onChange={num("limite_max")} required /></Field>
          <div className="field"><button type="submit" className="btn btn--primary">Crear</button></div>
        </div>
      </form>
      <div className="card card--flush">
        {datos.length === 0 ? <EmptyState /> : (
          <div className="table-wrap">
            <table className="data stack">
              <thead><tr><th>Receta</th><th>Espesor</th><th>Rango aceptable</th><th>Estado</th><th /></tr></thead>
              <tbody>
                {datos.map((r) => (
                  <tr key={r.id_receta}>
                    <td data-label="Receta">{r.nombre_receta}</td>
                    <td data-label="Espesor">{r.espesor_mm} mm</td>
                    <td data-label="Rango">{r.limite_min}° – {r.limite_max}°</td>
                    <td data-label="Estado"><span className={`badge ${r.activa ? "badge--info" : "badge--rechazado"}`}>{r.activa ? "Activa" : "Inactiva"}</span></td>
                    <td><button className="btn btn--secondary" onClick={() => editar(r.id_receta, { activa: !r.activa })}>{r.activa ? "Desactivar" : "Activar"}</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}

/** Configuración del umbral de rechazos consecutivos que dispara la alarma (UC-20). */
export function ConfiguracionPage() {
  const { datos, error, setError, cargar } = useLista("/alarmas/configuracion");
  const [aviso, setAviso] = useState("");

  async function guardar(id, umbral) {
    setAviso("");
    try {
      await api.patch(`/alarmas/configuracion/${id}`, { umbral_rechazos_consecutivos: Number(umbral) });
      setAviso("Configuración guardada.");
      void cargar();
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  return (
    <>
      <PageHeader title="Configuración de alarma" subtitle="Rechazos consecutivos dentro de un batch que disparan una alarma" />
      <Alert>{error}</Alert>
      <Alert kind="ok">{aviso}</Alert>
      {datos.map((c) => (
        <form key={c.id_config} className="card" style={{ maxWidth: 420 }} onSubmit={(e) => { e.preventDefault(); void guardar(c.id_config, new FormData(e.target).get("umbral")); }}>
          <Field label="Umbral de rechazos consecutivos" id={`umbral-${c.id_config}`} hint="Valor entre 1 y 100. La alarma es solo un registro: no detiene el proceso.">
            <input id={`umbral-${c.id_config}`} name="umbral" type="number" min="1" max="100" defaultValue={c.umbral_rechazos_consecutivos} />
          </Field>
          <button type="submit" className="btn btn--primary">Guardar</button>
        </form>
      ))}
    </>
  );
}

/** Consulta del registro de auditoría con filtros (UC-21). */
export function AuditoriaPage() {
  const { datos, error } = useLista("/auditoria", { limit: 200 });
  return (
    <>
      <PageHeader title="Auditoría" subtitle="Accesos y cambios de configuración (solo lectura)" />
      <Alert>{error}</Alert>
      <div className="card card--flush">
        {datos.length === 0 ? <EmptyState /> : (
          <div className="table-wrap">
            <table className="data stack">
              <thead><tr><th>Fecha</th><th>Acción</th><th>Entidad</th><th>Usuario</th><th>IP</th><th>Detalle</th></tr></thead>
              <tbody>
                {datos.map((l) => (
                  <tr key={l.id_log}>
                    <td data-label="Fecha">{formatearFecha(l.fecha_hora)}</td>
                    <td data-label="Acción">{l.accion}</td>
                    <td data-label="Entidad">{l.entidad_afectada}</td>
                    <td data-label="Usuario">{l.id_usuario ?? "—"}</td>
                    <td data-label="IP">{l.ip_origen || "—"}</td>
                    <td data-label="Detalle">{l.detalle || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
