const test = require('node:test'), assert = require('node:assert'), { slug } = require('../lib/i.js');
test('slug', () => assert.equal(slug('A b'), 'a-b'));
test('plant', { skip: !process.env.PLANT }, () => assert.equal(slug(' a'), 'a'));
