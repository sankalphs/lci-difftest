const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { Given, When, Then } = require('@cucumber/cucumber');
const rules = JSON.parse(readFileSync('features/discounts.json', 'utf8'));
Given('een lege mand', function () { this.lines = []; });
When('ik {int} maal {string} van {float} toevoeg', function (n, name, price) { this.lines.push([n, price]); });
Then('is het totaal {float}', function (want) {
  const cents = this.lines.reduce((s, [n, p]) => s + Math.round(n * p * 100 * (n >= rules.from ? 1 - rules.percent / 100 : 1)), 0);
  assert.equal(cents, Math.round(want * 100));
});
