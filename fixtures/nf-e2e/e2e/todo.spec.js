const { test, expect } = require('@playwright/test');
test('adds a todo', async ({ page }) => { await page.goto('/'); await page.getByLabel('New').fill('milk'); await page.getByRole('button').click(); await expect(page.locator('li')).toHaveText(['milk']); });
test('flaky passes on the retry', async ({ request }) => { expect((await request.get('/flaky')).status()).toBe(200); });
