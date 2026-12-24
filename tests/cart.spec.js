import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'
test('add', async ({ page }) => {
  await page.setContent(readFileSync('index.html', 'utf8'))
  await page.click('#add')
  await expect(page.locator('#n')).toHaveText('1')
})
