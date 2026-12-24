const t = require('node:test');
const a = require('node:assert');
t('secs', () => a.equal(require('..').secs('2m'), 120));
