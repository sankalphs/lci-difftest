import { expect, test } from 'vitest'
test('env', () => {
  const e = process.env
  console.log(JSON.stringify({ ci: e.CI, ga: e.GITHUB_ACTIONS, tty: [process.stdin.isTTY ?? null, process.stdout.isTTY ?? null], fc: e.FORCE_COLOR ?? null, nc: e.NO_COLOR ?? null }))
  expect(1).toBe(1)
})
