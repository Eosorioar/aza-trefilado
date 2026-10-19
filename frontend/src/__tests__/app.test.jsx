import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../context/AuthContext";
import { AppRoutes } from "../App";
import App from "../App";
import api from "../services/api";

vi.mock("../services/api", () => ({
  default: { post: vi.fn(), get: vi.fn(() => Promise.resolve({ data: [] })), patch: vi.fn(), put: vi.fn() },
  CLAVES_SESION: ["aza_token", "aza_rol", "aza_username"],
}));
vi.mock("recharts", () => {
  const Nada = ({ children }) => <div>{children}</div>;
  return { ResponsiveContainer: Nada, LineChart: Nada, BarChart: Nada, Line: Nada, Bar: Nada, XAxis: Nada, YAxis: Nada, CartesianGrid: Nada, Tooltip: Nada };
});

const en = (ruta, rol) => {
  if (rol) { sessionStorage.setItem("aza_token", "t"); sessionStorage.setItem("aza_rol", rol); sessionStorage.setItem("aza_username", "u"); }
  const DASH = { total_inspecciones: 0, total_aprobados: 0, total_rechazados: 0, total_sin_receta: 0, tasa_aprobacion: 0, tasa_rechazo: 0,
    total_batches: 0, total_alarmas: 0, alarmas_pendientes: 0, tendencia_angulo: [], produccion_por_receta: [] };
  api.get.mockImplementation((url) => Promise.resolve({ data: url === "/inspecciones/ultima" ? null : url === "/reportes/dashboard" ? DASH : [] }));
  return render(<MemoryRouter initialEntries={[ruta]}><AuthProvider><AppRoutes /></AuthProvider></MemoryRouter>);
};

describe("enrutamiento por rol", () => {
  it("raíz sin sesión → login", () => {
    en("/");
    expect(screen.getByRole("button", { name: "Ingresar" })).toBeInTheDocument();
  });
  it("ruta desconocida redirige a la raíz", () => {
    en("/no-existe");
    expect(screen.getByRole("button", { name: "Ingresar" })).toBeInTheDocument();
  });
  it("operador en la raíz va al monitor", async () => {
    en("/", "Operador");
    expect(await screen.findByRole("heading", { name: "Monitor de línea" })).toBeInTheDocument();
  });
  it("operador no entra a /dashboard ni a /admin", async () => {
    en("/dashboard", "Operador");
    expect(await screen.findByRole("heading", { name: "Monitor de línea" })).toBeInTheDocument();
  });
  it("administrador accede a usuarios", async () => {
    en("/admin/usuarios", "Administrador");
    expect(await screen.findByRole("heading", { name: "Usuarios" })).toBeInTheDocument();
  });
  it("gerencia no accede a administración y cae en el dashboard", async () => {
    en("/admin/auditoria", "Gerencia");
    expect(await screen.findByRole("heading", { name: "Dashboard de calidad" })).toBeInTheDocument();
  });
  it("la aplicación completa monta con BrowserRouter", () => {
    render(<App />);
    expect(screen.getByRole("button", { name: "Ingresar" })).toBeInTheDocument();
  });
});
