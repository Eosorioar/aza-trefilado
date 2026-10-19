import { test, expect } from "@playwright/test";
import { mkdirSync, readdirSync } from "node:fs";
import { iniciarSesion } from "./credenciales.js";

const DIR = "../docs/capturas";
mkdirSync(DIR, { recursive: true });
const foto = (page, nombre) => page.screenshot({ path: `${DIR}/${nombre}.png`, fullPage: false });
const esperar = (page) => page.waitForLoadState("networkidle");

test("capturas del manual", async ({ browser }) => {
  test.setTimeout(120_000);
  const nuevo = async (opts = {}) => (await browser.newContext({ viewport: { width: 1366, height: 800 }, ...opts })).newPage();

  // Login
  let page = await nuevo();
  await page.goto("/login");
  await foto(page, "01_login");
  await page.getByLabel("Usuario").fill("admin");
  await page.getByLabel("Contraseña").fill("mala");
  await page.getByRole("button", { name: "Ingresar" }).click();
  await page.getByRole("alert").waitFor();
  await foto(page, "02_login_error");

  // Operador
  page = await nuevo();
  await iniciarSesion(page, "operador");
  await esperar(page);
  await foto(page, "03_monitor_operador");
  await page.getByRole("button", { name: "Reconocer" }).first().click();
  await page.getByLabel("Comentario (opcional)").fill("Se revisó la salida de la trefila");
  await foto(page, "04_reconocer_alarma");

  // Supervisor
  page = await nuevo();
  await iniciarSesion(page, "supervisor");
  await esperar(page);
  await foto(page, "05_dashboard");
  await page.getByRole("link", { name: "Historial" }).click();
  await page.getByLabel("Estado").selectOption("RECHAZADO");
  await page.getByRole("button", { name: "Buscar" }).click();
  await esperar(page);
  await foto(page, "06_historial_filtrado");
  await page.locator("tbody tr").first().click();
  await page.getByRole("dialog").waitFor();
  await page.waitForTimeout(600);
  await foto(page, "07_detalle_inspeccion");
  await page.keyboard.press("Escape");
  await page.getByRole("link", { name: "Trazabilidad" }).click();
  await page.getByLabel("Lote (día de producción)").selectOption({ index: 1 });
  await page.getByText(/Batch 1/).first().waitFor();
  await foto(page, "08_trazabilidad");
  await page.getByRole("link", { name: "Alarmas" }).click();
  await esperar(page);
  await foto(page, "09_alarmas");

  // Administrador
  page = await nuevo();
  await iniciarSesion(page, "admin");
  await page.getByRole("link", { name: "Usuarios" }).click();
  await esperar(page);
  await foto(page, "10_admin_usuarios");
  await page.getByRole("link", { name: "Recetas" }).click();
  await esperar(page);
  await foto(page, "11_admin_recetas");
  await page.getByRole("link", { name: "Auditoría" }).click();
  await esperar(page);
  await foto(page, "12_admin_auditoria");

  // Móvil y tablet
  page = await nuevo({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  await iniciarSesion(page, "supervisor");
  await esperar(page);
  await foto(page, "13_movil_dashboard");
  await page.getByRole("button", { name: "Abrir menú" }).click();
  await page.waitForTimeout(500);
  await foto(page, "14_movil_menu");
  page = await nuevo({ viewport: { width: 820, height: 1000 } });
  await iniciarSesion(page, "operador");
  await esperar(page);
  await foto(page, "15_tablet_monitor");

  // Verifica que se generaron las 15 capturas del manual
  expect(readdirSync(DIR).filter((f) => f.endsWith(".png")).length).toBeGreaterThanOrEqual(15);
});
