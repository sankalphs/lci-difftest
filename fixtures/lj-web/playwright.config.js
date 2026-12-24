import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: 'tests', workers: 1, timeout: 20000, reporter: 'line',
  use: { channel: 'chrome', headless: process.env.HEADED !== '1' }
})
