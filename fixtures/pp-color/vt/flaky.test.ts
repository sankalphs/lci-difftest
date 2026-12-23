import { expect, test } from 'vitest'
let n = 0
test('flaky', { retry: 2 }, () => { n++; expect(n).toBe(2) })
test('logs', () => { console.log('::warning file=vt/flaky.test.ts,line=4,title=from test::hello'); console.error('err line') })
