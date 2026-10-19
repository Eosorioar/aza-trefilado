// Prueba de NAVEGABILIDAD (E2E): recorre las rutas principales por rol, valida
// redirecciones de seguridad, filtros, modal de detalle y comportamiento móvil.
import { test, expect } from "@playwright/test";
import { iniciarSesion } from "./credenciales.js";

const menu = (page) => page.getByRole("navigation", { name: "Navegación principal" });
const esMovil = (testInfo) => testInfo.project.name === "movil";

async function abrirMenuSiMovil(page, testInfo) {
  if (esMovil(testInfo)) await page.getByRole("button", { name: "Abrir menú" }).click();
}

async function irA(page, testInfo, nombre) {
  await abrirMenuSiMovil(page, testInfo);
  await menu(page).getByRole("link", { name: nombre }).click();
}

test.describe("Acceso y sesión", () => {
  test("NAV-01 credenciales inválidas muestran error genérico y no ingresan", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Usuario").fill("admin");
    await page.getByLabel("Contraseña").fill("incorrecta");
    await page.getByRole("button", { name: "Ingresar" }).click();
    await expect(page.getByRole("alert")).toContainText("Usuario o contraseña incorrectos");
    await expect(page).toHaveURL(/\/login/);
  });

  test("NAV-02 ruta protegida sin sesión redirige a /login", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/);
  });

  test("NAV-03 cerrar sesión impide volver a páginas protegidas", async ({ page }) => {
    await iniciarSesion(page, "supervisor");
    await expect(page).toHaveURL(/\/dashboard/);
    await page.getByRole("button", { name: "Salir" }).click();
    await expect(page).toHaveURL(/\/login/);
    await page.goto("/historial");
    await expect(page).toHaveURL(/\/login/);
  });
});

test.describe("Operador", () => {
  test("NAV-04 ve el monitor, solo su menú y no accede a administración", async ({ page }, testInfo) => {
    await iniciarSesion(page, "operador");
    await expect(page).toHaveURL(/\/monitor/);
    await expect(page.getByRole("heading", { name: "Última barra inspeccionada" })).toBeVisible();
    await expect(page.getByTestId("angulo-ultima")).toContainText("°");
    await abrirMenuSiMovil(page, testInfo);
    await expect(menu(page).getByRole("link")).toHaveText(["Monitor", "Alarmas", "Mi cuenta"].map((t) => new RegExp(t)));
    await page.goto("/admin/usuarios");
    await expect(page).toHaveURL(/\/monitor/);
  });

  test("NAV-05 reconoce una alarma pendiente con comentario", async ({ page }, testInfo) => {
    await iniciarSesion(page, "operador");
    await irA(page, testInfo, "Alarmas");
    const boton = page.getByRole("button", { name: "Reconocer" }).first();
    await expect(boton).toBeVisible();
    await boton.click();
    await page.getByLabel("Comentario (opcional)").fill("Revisado en máquina");
    await page.getByRole("button", { name: "Confirmar reconocimiento" }).click();
    await expect(page.getByRole("dialog")).toBeHidden();
  });
});

test.describe("Supervisor y Gerencia", () => {
  test("NAV-06 dashboard, historial con filtro y detalle de inspección", async ({ page }, testInfo) => {
    await iniciarSesion(page, "supervisor");
    await expect(page.getByText("Inspecciones", { exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Exportar CSV" })).toBeVisible();

    await irA(page, testInfo, "Historial");
    await page.getByLabel("Estado").selectOption("RECHAZADO");
    await page.getByRole("button", { name: "Buscar" }).click();
    const estados = page.locator("td[data-label='Estado']");
    await expect(estados.first()).toBeVisible();
    for (const t of await estados.allTextContents()) expect(t.trim()).toBe("RECHAZADO");

    await page.locator("tbody tr").first().click();
    const dialogo = page.getByRole("dialog");
    await expect(dialogo).toContainText("metricas.json");
    await expect(dialogo).toContainText("exit_angle_deg");
    await page.keyboard.press("Escape");
    await expect(dialogo).toBeHidden();
  });

  test("NAV-07 trazabilidad Lote → Batch → Inspección y asignación de receta", async ({ page }, testInfo) => {
    await iniciarSesion(page, "supervisor");
    await irA(page, testInfo, "Trazabilidad");
    const select = page.getByLabel("Lote (día de producción)");
    await select.selectOption({ index: 1 });
    await expect(page.getByText(/Batch 1/)).toBeVisible();
    await expect(page.getByLabel("Asignar receta del día")).toBeVisible();
  });

  test("NAV-08 Gerencia es de solo lectura: sin botón Reconocer ni administración", async ({ page }, testInfo) => {
    await iniciarSesion(page, "gerencia");
    await expect(page).toHaveURL(/\/dashboard/);
    await irA(page, testInfo, "Alarmas");
    await expect(page.getByRole("button", { name: "Reconocer" })).toHaveCount(0);
    await page.goto("/admin/usuarios");
    await expect(page).toHaveURL(/\/dashboard/);
  });
});

test.describe("Administrador", () => {
  test("NAV-09 crea usuario con política de contraseñas y revisa auditoría", async ({ page }, testInfo) => {
    const nombre = `prueba.${testInfo.project.name}`;
    await iniciarSesion(page, "admin");
    await irA(page, testInfo, "Usuarios");
    await page.getByLabel("Usuario", { exact: true }).fill(nombre);
    await page.getByLabel("Contraseña inicial").fill("12345678");
    await page.getByRole("button", { name: "Crear" }).click();
    await expect(page.getByRole("alert")).toBeVisible();          // contraseña común rechazada
    await page.getByLabel("Contraseña inicial").fill("una frase larga y segura 2026");
    await page.getByRole("button", { name: "Crear" }).click();
    await expect(page.getByText("Usuario creado.")).toBeVisible();
    await expect(page.locator("td", { hasText: nombre }).first()).toBeVisible();

    await irA(page, testInfo, "Auditoría");
    await expect(page.locator("td[data-label='Acción']", { hasText: /^crear$/ }).first()).toBeVisible();
  });

  test("NAV-10 recorre recetas y configuración de alarma", async ({ page }, testInfo) => {
    await iniciarSesion(page, "admin");
    await irA(page, testInfo, "Recetas");
    await expect(page.locator("td[data-label='Receta']", { hasText: "ALAMBRON-8" })).toBeVisible();
    await irA(page, testInfo, "Config. alarma");
    await page.getByLabel("Umbral de rechazos consecutivos").fill("4");
    await page.getByRole("button", { name: "Guardar" }).click();
    await expect(page.getByText("Configuración guardada.")).toBeVisible();
  });
});

test.describe("Diseño responsivo", () => {
  test("NAV-11 el menú se pliega en móvil y es fijo en escritorio", async ({ page }, testInfo) => {
    await iniciarSesion(page, "supervisor");
    const nav = menu(page);
    if (esMovil(testInfo)) {
      await expect(page.getByRole("button", { name: "Abrir menú" })).toBeVisible();
      await expect(nav).not.toBeInViewport();
      await page.getByRole("button", { name: "Abrir menú" }).click();
      await expect(nav).toBeInViewport();
    } else {
      await expect(page.getByRole("button", { name: "Abrir menú" })).toBeHidden();
      await expect(nav).toBeInViewport();
    }
  });

  test("NAV-12 sin desbordamiento horizontal en las pantallas principales", async ({ page }, testInfo) => {
    await iniciarSesion(page, "supervisor");
    for (const nombre of ["Dashboard", "Historial", "Trazabilidad", "Alarmas"]) {
      await irA(page, testInfo, nombre);
      await page.waitForLoadState("networkidle");
      const desborda = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
      expect(desborda, `desborde horizontal en ${nombre}`).toBe(false);
    }
  });
});
