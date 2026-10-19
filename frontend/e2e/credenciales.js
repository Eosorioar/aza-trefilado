// Deben coincidir con backend/scripts/run_e2e_server.py (solo entorno de pruebas).
export const USUARIOS = {
  admin: { user: "admin", pass: "Adm1n#E2E-Trefila26" },
  supervisor: { user: "supervisor1", pass: "Sup3r#E2E-Trefila26" },
  operador: { user: "operador1", pass: "Op3ra#E2E-Trefila26" },
  gerencia: { user: "gerencia1", pass: "Ger3n#E2E-Trefila26" },
};

export async function iniciarSesion(page, rol) {
  const { user, pass } = USUARIOS[rol];
  await page.goto("/login");
  await page.getByLabel("Usuario").fill(user);
  await page.getByLabel("Contraseña").fill(pass);
  await page.getByRole("button", { name: "Ingresar" }).click();
}
