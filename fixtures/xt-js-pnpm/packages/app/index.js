import { add } from '@xt/core';
export const total = (xs) => xs.reduce(add, 0);
// planted bug: off by one
export const average = (xs) => total(xs) / (xs.length + 1);
