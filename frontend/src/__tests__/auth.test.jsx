import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, act, renderHook } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { AuthProvider, useAuth } from "../context/AuthContext";
import ProtectedRoute from "../components/ProtectedRoute";
import LoginPage from "../pages/LoginPage";
import Layout from "../components/Layout";
import { useCierrePorInactividad } from "../hooks/useCierrePorInactividad";
import api from "../services/api";

vi.mock("../services/api", () => ({
  default: { post: vi.fn(), get: vi.fn(), patch: vi.fn(), put: vi.fn() },
  CLAVES_SESION: ["aza_token", "aza_rol", "aza_username"],
}));

function Sonda() {
  const { auth } = useAuth();
  return <span>{auth ? `${auth.username}:${auth.rol}` : "anonimo"}</span>;
}
const montar = (ui, ruta = "/") => render(<MemoryRouter initialEntries={[ruta]}><AuthProvider>{ui}</AuthProvider></MemoryRouter>);

beforeEach(() => vi.clearAllMocks());

describe("AuthContext y rutas protegidas", () => {
  it("login guarda la sesión en sessionStorage y logout la borra", async () => {
    api.post.mockResolvedValue({ data: { access_token: "tok", rol: "Supervisor", username: "ana" } });
    const wrapper = ({ children }) => <AuthProvider>{children}</AuthProvider>;
    const { result } = renderHook(() => useAuth(), { wrapper });
    await act(async () => { await result.current.login("ana", "x"); });
    expect(sessionStorage.getItem("aza_token")).toBe("tok");
    expect(result.current.auth.rol).toBe("Supervisor");
    act(() => result.current.logout());
    expect(sessionStorage.getItem("aza_token")).toBeNull();
    expect(result.current.auth).toBeNull();
  });
  it("useAuth fuera del proveedor lanza error", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    expect(() => renderHook(() => useAuth())).toThrow(/AuthProvider/);
    spy.mockRestore();
  });
  it("restaura la sesión existente", () => {
    sessionStorage.setItem("aza_token", "t"); sessionStorage.setItem("aza_rol", "Operador"); sessionStorage.setItem("aza_username", "op");
    montar(<Sonda />);
    expect(screen.getByText("op:Operador")).toBeInTheDocument();
  });
  const rutas = (roles) => (
    <Routes>
      <Route path="/login" element={<span>pantalla login</span>} />
      <Route path="/monitor" element={<span>pantalla monitor</span>} />
      <Route path="/" element={<ProtectedRoute allowedRoles={roles}><span>secreto</span></ProtectedRoute>} />
    </Routes>
  );
  it("sin sesión redirige a /login", () => {
    montar(rutas(["Administrador"]));
    expect(screen.getByText("pantalla login")).toBeInTheDocument();
  });
  it("con rol no permitido redirige al inicio de su rol", () => {
    sessionStorage.setItem("aza_token", "t"); sessionStorage.setItem("aza_rol", "Operador");
    montar(rutas(["Administrador"]));
    expect(screen.getByText("pantalla monitor")).toBeInTheDocument();
  });
  it("con rol permitido muestra el contenido", () => {
    sessionStorage.setItem("aza_token", "t"); sessionStorage.setItem("aza_rol", "Administrador");
    montar(rutas(["Administrador"]));
    expect(screen.getByText("secreto")).toBeInTheDocument();
  });
});

describe("LoginPage", () => {
  it("deshabilita el envío hasta completar los campos", async () => {
    montar(<LoginPage />);
    const boton = screen.getByRole("button", { name: "Ingresar" });
    expect(boton).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Usuario"), "ana");
    await userEvent.type(screen.getByLabelText("Contraseña"), "x");
    expect(boton).toBeEnabled();
  });
  it("muestra el mensaje del servidor ante credenciales inválidas", async () => {
    api.post.mockRejectedValue({ response: { status: 401, data: { detail: "Usuario o contraseña incorrectos" } } });
    montar(<LoginPage />);
    await userEvent.type(screen.getByLabelText("Usuario"), "ana");
    await userEvent.type(screen.getByLabelText("Contraseña"), "mala");
    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Usuario o contraseña incorrectos");
  });
  it("ingresa y navega al inicio del rol", async () => {
    api.post.mockResolvedValue({ data: { access_token: "t", rol: "Operador", username: "op" } });
    render(
      <MemoryRouter initialEntries={["/login"]}>
        <AuthProvider>
          <Routes><Route path="/login" element={<LoginPage />} /><Route path="/monitor" element={<span>monitor ok</span>} /></Routes>
        </AuthProvider>
      </MemoryRouter>
    );
    await userEvent.type(screen.getByLabelText("Usuario"), " op ");
    await userEvent.type(screen.getByLabelText("Contraseña"), "clave");
    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));
    await waitFor(() => expect(screen.getByText("monitor ok")).toBeInTheDocument());
    expect(api.post.mock.calls[0][1].get("username")).toBe("op");
  });
});

describe("Layout y cierre por inactividad", () => {
  it("muestra solo el menú del rol y permite salir", async () => {
    sessionStorage.setItem("aza_token", "t"); sessionStorage.setItem("aza_rol", "Gerencia"); sessionStorage.setItem("aza_username", "ger");
    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<span>login</span>} />
            <Route element={<Layout />}><Route path="/dashboard" element={<span>tablero</span>} /></Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );
    const nav = screen.getByRole("navigation", { name: "Navegación principal" });
    expect(nav).toHaveTextContent("Dashboard");
    expect(nav).not.toHaveTextContent("Usuarios");
    await userEvent.click(screen.getByRole("button", { name: "Abrir menú" }));
    expect(screen.getByRole("button", { name: "Abrir menú" })).toHaveAttribute("aria-expanded", "true");
    await userEvent.click(screen.getByRole("button", { name: "Salir" }));
    expect(screen.getByText("login")).toBeInTheDocument();
  });
  it("dispara el cierre tras el tiempo de inactividad y se reinicia con actividad", () => {
    vi.useFakeTimers();
    const alExpirar = vi.fn();
    renderHook(() => useCierrePorInactividad(true, alExpirar, 1000));
    vi.advanceTimersByTime(800);
    window.dispatchEvent(new Event("keydown"));
    vi.advanceTimersByTime(800);
    expect(alExpirar).not.toHaveBeenCalled();
    vi.advanceTimersByTime(300);
    expect(alExpirar).toHaveBeenCalledTimes(1);
    vi.useRealTimers();
  });
  it("no programa nada si la sesión no está activa", () => {
    vi.useFakeTimers();
    const alExpirar = vi.fn();
    renderHook(() => useCierrePorInactividad(false, alExpirar, 10));
    vi.advanceTimersByTime(100);
    expect(alExpirar).not.toHaveBeenCalled();
    vi.useRealTimers();
  });
});
