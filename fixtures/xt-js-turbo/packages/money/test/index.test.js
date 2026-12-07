const t=require('node:test'),a=require('node:assert');const {cents}=require('../dist/index.js');
t.test('money cents', () => a.equal(cents(1.239), 124));
t.test('money negative', () => a.equal(cents(-3), 0));
