import { defineConfig } from "@playwright/test";

const baseURL = `http://127.0.0.1:${process.env.ATLAS_PREVIEW_PORT || 4186}`;

export default defineConfig({
  testDir: "tests/browser",
  timeout: 60_000,
  workers: 1,
  use: {
    baseURL,
    viewport: { width: 1440, height: 900 },
    channel: process.env.PLAYWRIGHT_CHROME_CHANNEL || undefined,
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "node scripts/preview.mjs",
    url: baseURL,
    reuseExistingServer: !process.env.CI,
  },
});
