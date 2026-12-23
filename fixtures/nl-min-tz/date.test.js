const assert = require('assert');
const due = new Date('2026-03-01T03:00:00Z');
assert.strictEqual(due.getMonth() + 1 + '/' + due.getDate(), '2/28');
