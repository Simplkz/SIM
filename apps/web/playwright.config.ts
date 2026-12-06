import { defineConfig, devices } from "@playwright/test";

const baseURL = "http://127.0.0.1:4173";
const loopbackApiEnabled = process.env.SIMA_LOOPBACK_API_E2E === "true";
if (loopbackApiEnabled && process.env.SIMA_API_ORIGIN !== "http://127.0.0.1:4174") {
  throw new Error("Synthetic API browser checks require the fixed loopback origin.");
}

const webServers = [
  ...(loopbackApiEnabled
    ? [{
        command: "uv run --project ../api --locked --no-sync python -m uvicorn loopback_api_server:app --app-dir ../api/tests --host 127.0.0.1 --port 4174",
        url: "http://127.0.0.1:4174/health/live",
        reuseExistingServer: false,
        timeout: 120_000,
        env: {
          SIMA_LOOPBACK_API_E2E: "true",
          PYTHONPATH: "../api/src",
        },
        gracefulShutdown: { signal: "SIGTERM" as const, timeout: 2_000 },
      }]
    : []),
  {
    command: "npm run dev",
    url: baseURL,
    reuseExistingServer: !process.env.CI && !loopbackApiEnabled,
    timeout: 120_000,
  },
];

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL,
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: webServers,
});
