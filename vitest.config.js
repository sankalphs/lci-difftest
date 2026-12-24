import { defineConfig } from 'vitest/config'
import { playwright } from '@vitest/browser-playwright'
export default defineConfig({
  test: { include: ['unit/*.test.js'], browser: { enabled: true, headless: process.env.HEADED !== '1', screenshotFailures: false, provider: playwright({ launchOptions: { channel: 'chrome' } }), instances: [{ browser: 'chromium' }] } }
})
