import { expect, test } from 'vitest';
import { cart, render, total, discount } from '../src/cart.js';
test('renders', () => { document.body.innerHTML = render(cart); expect(document.body.innerHTML).toMatchSnapshot(); });
test('total', () => expect(total(cart)).toBeCloseTo(14.2));
test('env', () => expect(import.meta.env.VITE_API).toMatch(/^https/));
