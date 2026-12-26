import { defineConfig, devices } from '@playwright/test'

const PORT = 5173
const URL = `http://127.0.0.1:${PORT}`

/** E2E-Tests gegen den Vite-Server. Ein schon laufender Server wird mitbenutzt. */
export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 90_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL: URL,
    trace: 'off',
    locale: 'de-DE',
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } },
    { name: 'mobil', use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true } },
  ],
  webServer: {
    command: `npx vite --host 127.0.0.1 --port ${PORT} --strictPort`,
    url: URL,
    reuseExistingServer: true,
    timeout: 120_000,
  },
})
