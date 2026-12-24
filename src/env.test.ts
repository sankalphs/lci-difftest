import { expect, test } from 'vitest'
test('mode', () => expect(import.meta.env.MODE).toBe('test'))
test('name comes from the .env.local of the developer', () => expect(import.meta.env.VITE_NAME).toBe('Ada'))
