import { expect, test } from 'vitest'
import { day } from './format'
test('day in the zone of the author', () => expect(day(new Date('2026-03-01T03:00:00Z'))).toBe('2/28/2026'))
