import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../context/AuthContext";
import api from "../services/api";
import MonitorPage from "../pages/MonitorPage";
import DashboardPage from "../pages/DashboardPage";
import HistorialPage from "../pages/HistorialPage";
import TrazabilidadPage from "../pages/TrazabilidadPage";
import AlarmasPage from "../pages/AlarmasPage";
import CuentaPage from "../pages/CuentaPage";
import { UsuariosPage, RecetasPage, ConfiguracionPage, AuditoriaPage } from "../pages/AdminPages";
import DetalleInspeccion from "../components/DetalleInspeccion";

vi.mock("../services/api", () => ({
  default: { post: vi.fn(), get: vi.fn(), patch: vi.fn(), put: vi.fn() },
  CLAVES_SESION: ["aza_token", "aza_rol", "aza_username"],
}));
vi.mock("recharts", () => {
  const Nada = ({ children }) => <div>{children}</div>;
  return { ResponsiveContainer: Nada, LineChart: Nada, BarChart: Nada, Line: Nada, Bar: Nada, XAxis: Nada, YAxis: Nada, CartesianGrid: Nada, Tooltip: Nada };
});

const INSP = { id_inspeccion: 1, id_batch: 1, nombre_carpeta: "Trigger_0001_20261014_080000", numero_trigger: 1, angulo: 120, estado: "RECHAZADO",
  fecha_hora: "2026-10-14T08:00:00", observacion: null, codigo_lote: "L-20261014", numero_batch: 1, nombre_receta: "ALAMBRON-8", confianza_angulo: 0.9 };
const ALARMA = { id_alarma: 7, id_lote: 1, codigo_lote: "L-20261014", numero_batch: 1, id_inspeccion: 1, tipo_alarma: "X", descripcion: "3 rechazos consecutivos",
  angulo: 120, fecha_hora: "2026-10-14T08:03:00", reconocida_por: null, fecha_reconocimiento: null, comentario: null };

function sesion(rol) {
  sessionStorage.setItem("aza_token", "t"); sessionStorage.setItem("aza_rol", rol); sessionStorage.setItem("aza_username", "usr");
}
const montar = (ui) => render(<MemoryRouter><AuthProvider>{ui}</AuthProvider></MemoryRouter>);
function responder(mapa) {
  api.get.mockImplementation((url) => {
    const clave = Object.keys(mapa).find((k) => url === k);
    return clave ? Promise.resolve({ data: mapa[clave] }) : Promise.reject({ response: { status: 404, data: { detail: `sin mock ${url}` } } });
  });
}
beforeEach(() => { vi.clearAllMocks(); });

describe("MonitorPage", () => {
  it("muestra la última barra, el turno y la alarma pendiente", async () => {
    sesion("Operador");
    responder({ "/inspecciones/ultima": INSP, "/inspecciones": [INSP], "/alarmas": [ALARMA] });
    montar(<MonitorPage />);
    expect(await screen.findByTestId("angulo-ultima")).toHaveTextContent("120.0°");
    expect(screen.getAllByText("RECHAZADO").length).toBeGreaterThan(0);
    expect(screen.getByRole("alert")).toHaveTextContent("3 rechazos consecutivos");
    expect(screen.getByRole("button", { name: "Reconocer" })).toBeInTheDocument();
  });
  it("estado vacío y error de servidor", async () => {
    sesion("Operador");
    responder({ "/inspecciones/ultima": null, "/inspecciones": [], "/alarmas": [] });
    const { unmount } = montar(<MonitorPage />);
    expect(await screen.findByText("Aún no hay inspecciones registradas.")).toBeInTheDocument();
    unmount();
    api.get.mockRejectedValue({});
    montar(<MonitorPage />);
    expect(await screen.findByText("No se pudo obtener información del servidor.")).toBeInTheDocument();
  });
  it("Gerencia no puede reconocer alarmas", async () => {
    sesion("Gerencia");
    responder({ "/inspecciones/ultima": INSP, "/inspecciones": [INSP], "/alarmas": [ALARMA] });
    montar(<MonitorPage />);
    await screen.findByTestId("angulo-ultima");
    expect(screen.queryByRole("button", { name: "Reconocer" })).toBeNull();
  });
  it("reconoce una alarma enviando el comentario", async () => {
    sesion("Operador");
    responder({ "/inspecciones/ultima": INSP, "/inspecciones": [INSP], "/alarmas": [ALARMA] });
    api.patch.mockResolvedValue({ data: {} });
    montar(<MonitorPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Reconocer" }));
    await userEvent.type(screen.getByLabelText(/Comentario/), "ok");
    await userEvent.click(screen.getByRole("button", { name: "Confirmar reconocimiento" }));
    await waitFor(() => expect(api.patch).toHaveBeenCalledWith("/alarmas/7/reconocer", { comentario: "ok" }));
  });
  it("abre el detalle de una inspección", async () => {
    sesion("Supervisor");
    responder({ "/inspecciones/ultima": INSP, "/inspecciones": [INSP], "/alarmas": [], "/inspecciones/1": { ...INSP, metricas_json: { exit_angle_deg: 120 }, tiene_evidencia: false } });
    montar(<MonitorPage />);
    await userEvent.click(await screen.findByText("Trigger_0001_20261014_080000".slice(0, 0) + "1", { selector: "td[data-label='Trigger']" }));
    expect(await screen.findByRole("dialog")).toHaveTextContent("exit_angle_deg");
  });
  it("abre el detalle solo con el teclado: la fila recibe foco con Tab y se activa con Enter (INC-013)", async () => {
    sesion("Supervisor");
    responder({ "/inspecciones/ultima": INSP, "/inspecciones": [INSP], "/alarmas": [], "/inspecciones/1": { ...INSP, metricas_json: { exit_angle_deg: 120 }, tiene_evidencia: false } });
    montar(<MonitorPage />);
    const fila = await screen.findByRole("row", { name: "Ver detalle de la inspección 1" });
    expect(fila).toHaveAttribute("tabindex", "0");
    await userEvent.tab();
    expect(fila).toHaveFocus();
    await userEvent.keyboard("{Enter}");
    expect(await screen.findByRole("dialog")).toHaveTextContent("exit_angle_deg");
  });
});

describe("DetalleInspeccion", () => {
  it("carga la evidencia como imagen cuando existe", async () => {
    URL.createObjectURL = vi.fn(() => "blob:img"); URL.revokeObjectURL = vi.fn();
    api.get.mockImplementation((url) => url.endsWith("/evidencia")
      ? Promise.resolve({ data: new Blob(["x"]) })
      : Promise.resolve({ data: { ...INSP, metricas_json: { a: 1 }, tiene_evidencia: true } }));
    render(<DetalleInspeccion id={1} onClose={() => {}} />);
    expect(await screen.findByAltText(/Resultado del análisis/)).toHaveAttribute("src", "blob:img");
  });
  it("muestra el error si falla la carga", async () => {
    api.get.mockRejectedValue({ response: { data: { detail: "Inspección no encontrada" } } });
    render(<DetalleInspeccion id={9} onClose={() => {}} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Inspección no encontrada");
  });
});

describe("DashboardPage", () => {
  const DASH = { total_inspecciones: 91, total_aprobados: 80, total_rechazados: 11, total_sin_receta: 0, tasa_aprobacion: 87.9, tasa_rechazo: 12.1,
    total_batches: 9, total_alarmas: 2, alarmas_pendientes: 1, tendencia_angulo: [{ fecha: "2026-10-14", angulo_promedio: 50 }], produccion_por_receta: [{ receta: "A", total: 3 }] };
  it("renderiza KPIs y vuelve a consultar con el filtro de fechas", async () => {
    sesion("Gerencia");
    responder({ "/reportes/dashboard": DASH });
    montar(<DashboardPage />);
    expect(await screen.findByText("91")).toBeInTheDocument();
    expect(screen.getByText("87.9%")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Desde"), "2026-10-01");
    await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/reportes/dashboard", { params: { fecha_desde: "2026-10-01T00:00:00" } }));
  });
  it("con fechas invertidas muestra el aviso y no consulta el servidor", async () => {
    sesion("Supervisor");
    responder({ "/reportes/dashboard": DASH });
    montar(<DashboardPage />);
    expect(await screen.findByText("91")).toBeInTheDocument();
    api.get.mockClear();
    await userEvent.type(screen.getByLabelText("Desde"), "2026-10-20");
    await userEvent.type(screen.getByLabelText("Hasta"), "2026-10-10");
    expect(await screen.findByRole("alert")).toHaveTextContent("La fecha de inicio no puede ser posterior a la de fin.");
    expect(api.get).not.toHaveBeenCalledWith("/reportes/dashboard", { params: { fecha_desde: "2026-10-20T00:00:00", fecha_hasta: "2026-10-10T23:59:59" } });
  });
  it("exporta CSV", async () => {
    sesion("Supervisor");
    URL.createObjectURL = vi.fn(() => "blob:x"); URL.revokeObjectURL = vi.fn();
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    api.get.mockImplementation((url) => Promise.resolve({ data: url === "/reportes/export" ? new Blob(["a"]) : DASH }));
    montar(<DashboardPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Exportar CSV" }));
    await waitFor(() => expect(URL.createObjectURL).toHaveBeenCalled());
  });
  it("muestra el error si el servidor rechaza", async () => {
    sesion("Supervisor");
    api.get.mockRejectedValue({ response: { status: 403, data: { detail: "Su rol no tiene permiso para esta acción." } } });
    montar(<DashboardPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("no tiene permiso");
  });
  it("estados vacíos de los gráficos", async () => {
    sesion("Supervisor");
    responder({ "/reportes/dashboard": { ...DASH, tendencia_angulo: [], produccion_por_receta: [] } });
    montar(<DashboardPage />);
    await screen.findByText("91");
    expect(screen.getAllByText("Sin datos para mostrar.")).toHaveLength(2);
  });
});

describe("HistorialPage", () => {
  it("aplica filtros enviando los parámetros correctos", async () => {
    sesion("Supervisor");
    responder({ "/recetas": [{ id_receta: 1, nombre_receta: "ALAMBRON-8" }], "/inspecciones": [INSP] });
    montar(<HistorialPage />);
    expect(await screen.findByText("L-20261014")).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText("Estado"), "RECHAZADO");
    await userEvent.type(screen.getByLabelText("Lote"), "L-1");
    await userEvent.click(screen.getByRole("button", { name: "Buscar" }));
    await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/inspecciones", { params: { limit: 20, offset: 0, estado: "RECHAZADO", codigo_lote: "L-1" } }));
  });
  it("con fechas invertidas muestra el aviso y no busca", async () => {
    sesion("Supervisor");
    responder({ "/recetas": [], "/inspecciones": [INSP] });
    montar(<HistorialPage />);
    expect(await screen.findByText("L-20261014")).toBeInTheDocument();
    api.get.mockClear();
    await userEvent.type(screen.getByLabelText("Desde"), "2026-10-20");
    await userEvent.type(screen.getByLabelText("Hasta"), "2026-10-10");
    await userEvent.click(screen.getByRole("button", { name: "Buscar" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("La fecha de inicio no puede ser posterior a la de fin.");
    expect(api.get).not.toHaveBeenCalled();
  });
  it("abre el detalle con el teclado (Espacio) y no reacciona a otras teclas (INC-013)", async () => {
    sesion("Supervisor");
    responder({ "/recetas": [], "/inspecciones": [INSP], "/inspecciones/1": { ...INSP, metricas_json: { exit_angle_deg: 120 }, tiene_evidencia: false } });
    montar(<HistorialPage />);
    const fila = await screen.findByRole("row", { name: "Ver detalle de la inspección 1" });
    fila.focus();
    await userEvent.keyboard("a");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    await userEvent.keyboard(" ");
    expect(await screen.findByRole("dialog")).toHaveTextContent("exit_angle_deg");
  });
  it("sin resultados muestra estado vacío y maneja errores", async () => {
    sesion("Supervisor");
    responder({ "/recetas": [], "/inspecciones": [] });
    const { unmount } = montar(<HistorialPage />);
    expect(await screen.findByText("No hay inspecciones con esos filtros.")).toBeInTheDocument();
    unmount();
    api.get.mockRejectedValue({});
    montar(<HistorialPage />);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });
});

describe("TrazabilidadPage", () => {
  const TRAZA = { id_lote: 1, codigo_lote: "L-20261014", total_batches: 1, total_inspecciones: 1, total_aprobadas: 0, total_rechazadas: 1, porcentaje_aprobacion: 0, receta: null,
    batches: [{ id_batch: 1, numero_batch: 1, fecha_inicio: "2026-10-14T08:00:00", fecha_fin: "2026-10-14T08:10:00", total: 1, aprobadas: 0, rechazadas: 1,
      inspecciones: [{ id_inspeccion: 1, nombre_carpeta: "Trigger_0001_20261014_080000", angulo: 120, estado: "RECHAZADO", fecha_hora: "2026-10-14T08:00:00" }] }] };
  it("muestra la jerarquía y permite asignar receta a Supervisor", async () => {
    sesion("Supervisor");
    responder({ "/lotes": [{ id_lote: 1, codigo_lote: "L-20261014" }], "/recetas": [{ id_receta: 2, nombre_receta: "ALAMBRON-8", espesor_mm: 8 }], "/lotes/1/trazabilidad": TRAZA });
    api.put.mockResolvedValue({ data: {} });
    const confirmar = vi.spyOn(window, "confirm").mockReturnValue(true);
    montar(<TrazabilidadPage />);
    await userEvent.selectOptions(await screen.findByLabelText("Lote (día de producción)"), "1");
    expect(await screen.findByText("Batch 1")).toBeInTheDocument();
    expect(screen.getByText("Sin receta")).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText("Asignar receta del día"), "2");
    expect(confirmar).toHaveBeenCalled();
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/lotes/1/receta", { id_receta: 2 }));
    expect(await screen.findByText(/Receta del día actualizada/)).toBeInTheDocument();
    confirmar.mockRestore();
  });
  it("no cambia la receta si el supervisor cancela la confirmación", async () => {
    sesion("Supervisor");
    responder({ "/lotes": [{ id_lote: 1, codigo_lote: "L-20261014" }], "/recetas": [{ id_receta: 2, nombre_receta: "ALAMBRON-8", espesor_mm: 8 }], "/lotes/1/trazabilidad": TRAZA });
    api.put.mockClear();
    const confirmar = vi.spyOn(window, "confirm").mockReturnValue(false);
    montar(<TrazabilidadPage />);
    await userEvent.selectOptions(await screen.findByLabelText("Lote (día de producción)"), "1");
    await screen.findByText("Batch 1");
    await userEvent.selectOptions(screen.getByLabelText("Asignar receta del día"), "2");
    expect(confirmar).toHaveBeenCalled();
    expect(api.put).not.toHaveBeenCalled();
    expect(screen.queryByText(/Receta del día actualizada/)).toBeNull();
    confirmar.mockRestore();
  });
  it("Gerencia no ve la asignación de receta", async () => {
    sesion("Gerencia");
    responder({ "/lotes": [{ id_lote: 1, codigo_lote: "L-20261014" }], "/recetas": [], "/lotes/1/trazabilidad": TRAZA });
    montar(<TrazabilidadPage />);
    await userEvent.selectOptions(await screen.findByLabelText("Lote (día de producción)"), "1");
    await screen.findByText("Batch 1");
    expect(screen.queryByLabelText("Asignar receta del día")).toBeNull();
  });
  it("muestra error de carga inicial", async () => {
    sesion("Supervisor");
    api.get.mockRejectedValue({ response: { data: { detail: "falló" } } });
    montar(<TrazabilidadPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("falló");
  });
});

describe("AlarmasPage", () => {
  it("lista alarmas y filtra pendientes", async () => {
    sesion("Supervisor");
    responder({ "/alarmas": [ALARMA, { ...ALARMA, id_alarma: 8, reconocida_por: 1, fecha_reconocimiento: "2026-10-14T09:00:00" }] });
    montar(<AlarmasPage />);
    expect(await screen.findAllByText("L-20261014")).toHaveLength(2);
    expect(screen.getAllByRole("button", { name: "Reconocer" })).toHaveLength(1);
    await userEvent.click(screen.getByLabelText("Solo pendientes"));
    await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/alarmas", { params: { solo_pendientes: true } }));
  });
  it("vacío para Gerencia sin botones", async () => {
    sesion("Gerencia");
    responder({ "/alarmas": [] });
    montar(<AlarmasPage />);
    expect(await screen.findByText("No hay alarmas registradas.")).toBeInTheDocument();
  });
});

describe("CuentaPage", () => {
  it("valida que las contraseñas coincidan y cambia la clave", async () => {
    sesion("Operador");
    api.post.mockResolvedValue({ data: {} });
    montar(<CuentaPage />);
    await userEvent.type(screen.getByLabelText("Contraseña actual"), "vieja");
    await userEvent.type(screen.getByLabelText("Contraseña nueva"), "una frase muy larga 1");
    await userEvent.type(screen.getByLabelText("Repetir contraseña nueva"), "distinta");
    await userEvent.click(screen.getByRole("button", { name: "Guardar contraseña" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("no coinciden");
    expect(api.post).not.toHaveBeenCalled();
    await userEvent.clear(screen.getByLabelText("Repetir contraseña nueva"));
    await userEvent.type(screen.getByLabelText("Repetir contraseña nueva"), "una frase muy larga 1");
    await userEvent.click(screen.getByRole("button", { name: "Guardar contraseña" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/auth/cambiar-password", { password_actual: "vieja", password_nueva: "una frase muy larga 1" }));
  });
  it("muestra el error de política del servidor", async () => {
    sesion("Operador");
    api.post.mockRejectedValue({ response: { data: { detail: "Es una contraseña común o comprometida." } } });
    montar(<CuentaPage />);
    await userEvent.type(screen.getByLabelText("Contraseña actual"), "a");
    await userEvent.type(screen.getByLabelText("Contraseña nueva"), "12345678");
    await userEvent.type(screen.getByLabelText("Repetir contraseña nueva"), "12345678");
    await userEvent.click(screen.getByRole("button", { name: "Guardar contraseña" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("común");
  });
});

describe("Pantallas de administración", () => {
  it("UsuariosPage crea, cambia rol y desactiva", async () => {
    sesion("Administrador");
    const U = { id_usuario: 3, username: "ana", rol: "Operador", activo: true, fecha_creacion: "2026-10-01T00:00:00" };
    responder({ "/usuarios": [U] });
    api.post.mockResolvedValue({ data: {} }); api.patch.mockResolvedValue({ data: {} });
    montar(<UsuariosPage />);
    await userEvent.type(await screen.findByLabelText("Usuario"), "nuevo");
    await userEvent.type(screen.getByLabelText("Contraseña inicial"), "una clave bien larga 1");
    await userEvent.click(screen.getByRole("button", { name: "Crear" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/usuarios", { username: "nuevo", password: "una clave bien larga 1", rol: "Operador" }));
    expect(await screen.findByText("Usuario creado.")).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText("Rol de ana"), "Supervisor");
    expect(api.patch).toHaveBeenCalledWith("/usuarios/3", { rol: "Supervisor" });
    await userEvent.click(screen.getByRole("button", { name: "Desactivar" }));
    expect(api.patch).toHaveBeenCalledWith("/usuarios/3", { activo: false });
  });
  it("UsuariosPage muestra el rechazo por contraseña débil", async () => {
    sesion("Administrador");
    responder({ "/usuarios": [] });
    api.post.mockRejectedValue({ response: { data: { detail: "Es una contraseña común o comprometida." } } });
    montar(<UsuariosPage />);
    await userEvent.type(await screen.findByLabelText("Usuario"), "x.y");
    await userEvent.type(screen.getByLabelText("Contraseña inicial"), "12345678");
    await userEvent.click(screen.getByRole("button", { name: "Crear" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("común");
  });
  it("RecetasPage crea y activa/desactiva", async () => {
    sesion("Administrador");
    responder({ "/recetas": [{ id_receta: 1, nombre_receta: "ALAMBRON-8", espesor_mm: 8, limite_min: 0, limite_max: 90, activa: true }] });
    api.post.mockResolvedValue({ data: {} }); api.patch.mockResolvedValue({ data: {} });
    montar(<RecetasPage />);
    await userEvent.type(await screen.findByLabelText("Nombre"), "NUEVA");
    await userEvent.click(screen.getByRole("button", { name: "Crear" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/recetas", { nombre_receta: "NUEVA", espesor_mm: 8, limite_min: 0, limite_max: 90 }));
    await userEvent.click(screen.getByRole("button", { name: "Desactivar" }));
    expect(api.patch).toHaveBeenCalledWith("/recetas/1", { activa: false });
  });
  it("ConfiguracionPage guarda el umbral y AuditoriaPage lista eventos", async () => {
    sesion("Administrador");
    responder({ "/alarmas/configuracion": [{ id_config: 1, nombre: "r", umbral_rechazos_consecutivos: 3, activa: true }] });
    api.patch.mockResolvedValue({ data: {} });
    const { unmount } = montar(<ConfiguracionPage />);
    const campo = await screen.findByLabelText("Umbral de rechazos consecutivos");
    await userEvent.clear(campo); await userEvent.type(campo, "4");
    await userEvent.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.patch).toHaveBeenCalledWith("/alarmas/configuracion/1", { umbral_rechazos_consecutivos: 4 }));
    unmount();
    responder({ "/auditoria": [{ id_log: 1, id_usuario: 1, accion: "login_ok", entidad_afectada: "usuario", fecha_hora: "2026-10-14T08:00:00", detalle: null, ip_origen: "1.2.3.4" }] });
    montar(<AuditoriaPage />);
    const fila = (await screen.findByText("login_ok")).closest("tr");
    expect(within(fila).getByText("1.2.3.4")).toBeInTheDocument();
  });
});
