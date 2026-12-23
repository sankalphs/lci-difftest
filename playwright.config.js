const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testDir: 'e2e', retries: process.env.CI ? 1 : 0, workers: 1, forbidOnly: !!process.env.CI, timeout: 15000,
  reporter: process.env.CI ? [['blob'], ['line'], ['github']] : 'list',
  use: { baseURL: 'http://localhost:3100', trace: 'on-first-retry', screenshot: 'only-on-failure', launchOptions: { executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome', args: ['--no-sandbox'] } },
  webServer: { command: 'node server.js', url: 'http://localhost:3100', reuseExistingServer: !process.env.CI, stdout: 'pipe' },
});
