const t=require('node:test'),a=require('node:assert');const {price}=require('../dist/index.js');
t.test('web price', () => a.equal(price(2), '$2.00'));
