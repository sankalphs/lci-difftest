const { hash } = require('node:crypto'); // since Node 20.12
console.log('DIFF::sha=' + hash('sha256', 'a').slice(0, 8));
