import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests/browser",
  workers: 2,
  // A shared runner occasionally starves one test past its timeout. Local runs stay strict.
  retries: process.env.CI ? 2 : 0,
  forbidOnly: !!process.env.CI,
  use: {
    baseURL: process.env.ATLAS_TEST_URL,
    viewport: { width: 1440, height: 900 },
    channel: process.env.PLAYWRIGHT_CHROME_CHANNEL || undefined,
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "node scripts/preview.mjs",
    env: { ATLAS_PREVIEW_PORT: process.env.ATLAS_PREVIEW_PORT || "0" },
    wait: { stdout: /Atlas preview at (?<atlas_test_url>http:\/\/127\.0\.0\.1:\d+)/ },
  },
});
