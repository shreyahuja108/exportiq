import { defineConfig } from "@playwright/test";

const port = process.env.WEB_PORT || "5173";
const baseURL = "http://127.0.0.1:" + port;
export default defineConfig({
  testDir: "e2e",
  use: { baseURL, browserName: "chromium" },
  webServer: {
    command: "npm run dev -- --host 127.0.0.1 --strictPort --port " + port,
    url: baseURL,
    reuseExistingServer: process.env.ISOLATED_WEB !== "1",
  },
});
