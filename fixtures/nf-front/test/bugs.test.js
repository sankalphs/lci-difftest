import { expect, test } from 'vitest';
import { discount, cart } from '../src/cart.js';
test('discount', () => expect(discount(100, 0.1)).toBe(90)); // planted
test('new snapshot in CI', () => expect(cart).toMatchSnapshot()); // planted: snapshot is not committed
