const { test, expect } = require('@playwright/test');
test('no baseline in CI', async ({ page }) => { await page.goto('/'); await expect(page).toHaveScreenshot('home.png'); }); // planted: baseline is not committed
test('title', async ({ page }) => { await page.goto('/'); await expect(page).toHaveTitle('Todos'); });
