import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests/browser",
  timeout: 60_000,
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:4186",
    viewport: { width: 1440, height: 900 },
    channel: process.env.PLAYWRIGHT_CHROME_CHANNEL || undefined,
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "node_modules/.bin/sirv out --dev --host 127.0.0.1 --port 4186 --etag --quiet",
    url: "http://127.0.0.1:4186",
    reuseExistingServer: !process.env.CI,
  },
});
