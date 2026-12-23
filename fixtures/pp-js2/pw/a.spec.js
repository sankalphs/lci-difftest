import { expect, test } from '@playwright/test'
test('ok', async () => {})
test('planted', async () => { expect(1, 'msg 100%').toBe(2) })
test('snapshot new', async () => { expect('v').toMatchSnapshot('v.txt') })
let n = 0
test('flaky', async ({}, info) => { expect(info.retry).toBe(1) })
test.skip('sk', async () => {})
test('info', async ({}, info) => { console.log('workers', info.config.workers, 'ci', process.env.CI, info.config.metadata?.ci ? JSON.stringify(Object.keys(info.config.metadata.ci).sort()) : null) })
