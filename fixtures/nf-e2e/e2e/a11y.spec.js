const { test, expect } = require('@playwright/test'); const fs = require('fs');
test('a11y: "no" violations <planted> 100%', async ({ page }) => { // planted: the image has no alt text
  await page.goto('/'); await page.addScriptTag({ path: require.resolve('axe-core') });
  const v = (await page.evaluate(() => axe.run())).violations.map((x) => x.id); expect(v).toEqual([]); });
