import { defineConfig, devices } from "@playwright/test";

// Against the deployed site when PLAYGROUND_URL is set (the post-deploy smoke test),
// otherwise against the local static export in ./out.
const remote = process.env.PLAYGROUND_URL;
const port = 4792;

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: remote ?? `http://localhost:${port}`,
    trace: "off",
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_PATH
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH }
      : {},
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone", use: { ...devices["Pixel 7"] } },
  ],
  webServer: remote
    ? undefined
    : {
        command: "node scripts/serve-out.mjs",
        url: `http://localhost:${port}/playground`,
        reuseExistingServer: !process.env.CI,
      },
});
