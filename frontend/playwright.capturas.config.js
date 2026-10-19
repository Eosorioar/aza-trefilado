import base from "./playwright.config.js";
import { defineConfig } from "@playwright/test";

/** Genera las capturas del manual de usuario: npx playwright test -c playwright.capturas.config.js */
export default defineConfig({
  ...base,
  testMatch: /capturas\.captura\.js/,
  reporter: [["list"]],
  projects: base.projects.filter((p) => p.name === "escritorio"),
});
