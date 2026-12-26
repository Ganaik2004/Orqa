import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  globalSetup: './e2e/global-setup.ts',
  globalTeardown: './e2e/global-teardown.ts',
  timeout: 60_000,
  // Serial on purpose: both specs share one daemon and one-time codes are
  // single-use, so they must never run in parallel workers.
  workers: 1,
  use: {
    headless: true,
    baseURL: 'http://localhost:5173',
  },
  webServer: {
    command: 'VITE_DAEMON_TARGET=http://127.0.0.1:7422 pnpm dev',
    url: 'http://localhost:5173',
    reuseExistingServer: false,
    timeout: 120_000,
  },
})
