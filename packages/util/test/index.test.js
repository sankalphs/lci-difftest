const t=require('node:test'),a=require('node:assert');const {clamp}=require('../dist/index.js');
t.test('util clamp low', () => a.equal(clamp(-1, 0, 5), 0));
t.test('util clamp high', () => a.equal(clamp(9, 0, 5), 5));
