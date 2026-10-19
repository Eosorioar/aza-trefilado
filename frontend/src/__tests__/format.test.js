import { describe, it, expect, vi } from "vitest";
import {
  claseEstado, formatearAngulo, formatearFecha, mensajeError, evaluarPassword, navParaRol, descargarBlob, ROL, HOME_BY_ROLE,
} from "../utils/format";

describe("utilidades de formato", () => {
  it("convierte estados a clases CSS", () => {
    expect(claseEstado("SIN RECETA")).toBe("sin-receta");
    expect(claseEstado("APROBADO")).toBe("aprobado");
    expect(claseEstado(undefined)).toBe("");
  });
  it("formatea ángulos y fechas inválidas", () => {
    expect(formatearAngulo(45.26)).toBe("45.3°");
    expect(formatearAngulo(null)).toBe("—");
    expect(formatearFecha(null)).toBe("—");
    expect(formatearFecha("no-es-fecha")).toBe("—");
    expect(formatearFecha("2026-10-14T08:00:00")).toContain("2026");
  });
  it("extrae mensajes de error de la API", () => {
    expect(mensajeError({ response: { data: { detail: "Cuenta bloqueada" } } })).toBe("Cuenta bloqueada");
    expect(mensajeError({ response: { data: { detail: [{ msg: "a" }, { msg: "b" }] } } })).toBe("a b");
    expect(mensajeError({ response: { status: 429, data: {} } })).toMatch(/Demasiados/);
    expect(mensajeError({})).toMatch(/conexión/);
    expect(mensajeError({ response: { status: 500, data: {} } }, "X")).toBe("X");
  });
  it("evalúa la fortaleza de contraseña", () => {
    expect(evaluarPassword("").nivel).toBe(0);
    expect(evaluarPassword("corta").nivel).toBe(1);
    expect(evaluarPassword("mediana12").nivel).toBe(2);
    expect(evaluarPassword("una frase bastante larga").nivel).toBe(3);
  });
  it("arma el menú según el rol (RBAC visual)", () => {
    const etiquetas = (r) => navParaRol(r).map((i) => i.label);
    expect(etiquetas(ROL.OPERADOR)).toEqual(["Monitor", "Alarmas", "Mi cuenta"]);
    expect(etiquetas(ROL.GERENCIA)).not.toContain("Usuarios");
    expect(etiquetas(ROL.ADMIN)).toContain("Auditoría");
    expect(HOME_BY_ROLE[ROL.OPERADOR]).toBe("/monitor");
  });
  it("descarga un blob creando y liberando la URL", () => {
    URL.createObjectURL = vi.fn(() => "blob:x");
    URL.revokeObjectURL = vi.fn();
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    descargarBlob(new Blob(["a"]), "f.csv");
    expect(click).toHaveBeenCalled();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:x");
  });
});
