const assert = require('assert');

function add(a, b) {
  return a - b; // planted bug
}

assert.strictEqual(add(2, 3), 5);
console.log('ok');
