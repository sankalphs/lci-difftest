const a = require('node:assert'); const slug = s => s.toLowerCase().replace(' ', '-');
a.strictEqual(slug('A B'), 'a-b'); console.log('web ok');
