import test from 'node:test'
import assert from 'node:assert/strict'
import {wait} from '../src/wait.ts'

test('throws on no number', async () => { await assert.rejects(wait(NaN), /not a number/) })
test('waits', async () => { const t = Date.now(); await wait(50); assert.ok(Date.now() - t >= 49) })
