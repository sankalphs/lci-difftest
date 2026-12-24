const test = require('node:test')
const assert = require('node:assert')
const { title } = require('../src/notes')
test('title', () => { assert.equal(title(['a']), '1 note'); assert.equal(title([]), '0 notes') })
