import { defineConfig, devices } from "@playwright/test";

// Starter hele appen (backend + frontend) i demomodus med `npm run dev` fra repo-roten,
// slik at testene kjører uten nett og uten API-nøkkel.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "npm run dev",
    cwd: "..",
    // Svarer bare når både Next.js og FastAPI er oppe.
    url: "http://127.0.0.1:3000/api/status",
    timeout: 180_000,
    reuseExistingServer: false,
    env: { DEMO_MODE: "true" },
    stdout: "pipe",
    stderr: "pipe",
  },
});
