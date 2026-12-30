import { defineConfig } from '@playwright/test';
import { existsSync } from 'node:fs';

// E2E config (Increment 6). The backend must already be running and seeded
// (see e2e/README.md); this config only serves the built frontend via
// `vite preview` unless E2E_BASE_URL points at an already-running server.
//
// Chromium: `npx playwright install chromium` normally. In the Muse runtime
// cell that download is policy-blocked; the maintained sandboxed Chromium at
// /opt/hatch/bin/hatch-chromium-sandbox is used instead when present.
const SANDBOX_CHROMIUM = '/opt/hatch/bin/hatch-chromium-sandbox';
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_PATH
  || (existsSync(SANDBOX_CHROMIUM) ? SANDBOX_CHROMIUM : undefined);

const baseURL = process.env.E2E_BASE_URL || 'http://127.0.0.1:4173';

export default defineConfig({
  testDir: './e2e',
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    launchOptions: executablePath ? { executablePath } : {},
  },
  projects: [
    { name: 'desktop-1280', use: { viewport: { width: 1280, height: 800 } } },
    { name: 'mobile-390', use: { viewport: { width: 390, height: 844 } } },
  ],
  webServer: process.env.E2E_BASE_URL ? undefined : {
    command: 'npm run build && npx vite preview --port 4173 --host 127.0.0.1',
    url: 'http://127.0.0.1:4173',
    reuseExistingServer: true,
    timeout: 180_000,
  },
});
