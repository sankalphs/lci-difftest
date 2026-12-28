const t = require('node:test'), a = require('assert');
t('one', () => a.equal(require('hello').v, 1));
t('two', () => a.equal(1, 2));
