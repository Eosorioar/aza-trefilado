import { defineConfig, devices } from "@playwright/test";

const BACKEND_PORT = 8000;
const FRONT_PORT = 5173;

/** La prueba de navegabilidad levanta backend (BD temporal + datos simulados) y frontend. */
export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"], ["html", { open: "never", outputFolder: "e2e-report" }]],
  use: { baseURL: `http://localhost:${FRONT_PORT}`, trace: "retain-on-failure", screenshot: "only-on-failure" },
  projects: [
    { name: "escritorio", use: { ...devices["Desktop Chrome"], launchOptions: { executablePath: process.env.CHROMIUM_PATH || undefined } } },
    { name: "movil", use: { ...devices["Pixel 7"], launchOptions: { executablePath: process.env.CHROMIUM_PATH || undefined } } },
  ],
  webServer: [
    {
      command: "python scripts/run_e2e_server.py",
      cwd: "../backend",
      url: `http://localhost:${BACKEND_PORT}/health`,
      reuseExistingServer: false,
      timeout: 90_000,
    },
    {
      command: `npm run dev -- --host localhost --port ${FRONT_PORT}`,
      url: `http://localhost:${FRONT_PORT}`,
      reuseExistingServer: true,
      timeout: 60_000,
    },
  ],
});
