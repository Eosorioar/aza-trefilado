import { describe, it, expect, vi, beforeEach } from "vitest";
import api from "../services/api";

function adaptador(status, data = {}) {
  return (config) => (status < 400 ? Promise.resolve({ data, status, config, headers: {}, statusText: "" })
    : Promise.reject(Object.assign(new Error("x"), { config, response: { status, data, config } })));
}

describe("cliente HTTP", () => {
  beforeEach(() => sessionStorage.clear());

  it("adjunta el token JWT de sesión", async () => {
    sessionStorage.setItem("aza_token", "abc");
    let cabecera;
    await api.get("/x", { adapter: (c) => { cabecera = c.headers.Authorization; return adaptador(200)(c); } });
    expect(cabecera).toBe("Bearer abc");
  });

  it("no envía Authorization sin sesión", async () => {
    let cabecera = "no";
    await api.get("/x", { adapter: (c) => { cabecera = c.headers.Authorization; return adaptador(200)(c); } });
    expect(cabecera).toBeUndefined();
  });

  it("ante 401 limpia la sesión y redirige a /login", async () => {
    sessionStorage.setItem("aza_token", "abc"); sessionStorage.setItem("aza_rol", "Operador");
    const assign = vi.fn();
    vi.stubGlobal("location", { pathname: "/monitor", assign });
    await expect(api.get("/inspecciones", { adapter: adaptador(401) })).rejects.toBeTruthy();
    expect(sessionStorage.getItem("aza_token")).toBeNull();
    expect(assign).toHaveBeenCalledWith("/login");
    vi.unstubAllGlobals();
  });

  it("un 401 del propio login NO redirige (credenciales inválidas)", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { pathname: "/login", assign });
    await expect(api.post("/auth/login", {}, { adapter: adaptador(401) })).rejects.toBeTruthy();
    expect(assign).not.toHaveBeenCalled();
    vi.unstubAllGlobals();
  });

  it("otros errores se propagan sin tocar la sesión", async () => {
    sessionStorage.setItem("aza_token", "abc");
    await expect(api.get("/x", { adapter: adaptador(500) })).rejects.toBeTruthy();
    expect(sessionStorage.getItem("aza_token")).toBe("abc");
  });
});
