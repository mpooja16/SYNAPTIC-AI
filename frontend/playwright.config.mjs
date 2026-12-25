import { defineConfig } from '@playwright/test'
import process from 'node:process'
import { URL } from 'node:url'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

// The Python runner supplies an isolated URL. Direct Playwright invocations
// start the same services on the default local ports.
const managedExternally = Boolean(process.env.SYNAPTIC_E2E_URL)
const baseURL = process.env.SYNAPTIC_E2E_URL || 'http://127.0.0.1:5173'
const parsedBaseURL = new URL(baseURL)
if (!['http:', 'https:'].includes(parsedBaseURL.protocol)) {
  throw new Error('SYNAPTIC_E2E_URL must be an HTTP(S) URL')
}
// Keep Playwright's disposable output outside OneDrive-synced directories.
process.env.SYNAPTIC_E2E_ARTIFACTS ||= join(tmpdir(), `synaptic-playwright-${process.pid}`)

export default defineConfig({
  testDir: './e2e',
  outputDir: process.env.SYNAPTIC_E2E_ARTIFACTS || './test-results',
  workers: 1,
  timeout: 45000,
  reporter: [['list'], ['junit', { outputFile: '../reports/playwright.xml' }]],
  globalSetup: managedExternally ? undefined : './e2e/global-setup.mjs',
  globalTeardown: managedExternally ? undefined : './e2e/global-teardown.mjs',
  use: {
    baseURL,
    viewport: { width: 1280, height: 720 },
    channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome',
    trace: 'retain-on-failure',
  },
})
