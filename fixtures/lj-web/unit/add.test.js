import { expect, test } from 'vitest'
test('dom', () => { document.body.innerHTML = '<p>hi</p>'; expect(document.querySelector('p').textContent).toBe('hi') })
