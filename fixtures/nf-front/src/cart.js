export const cart = [{ n: 'tea', q: 2, p: 3.1 }, { n: 'mug', q: 1, p: 8 }];
export const total = (c) => c.reduce((s, i) => s + i.q * i.p, 0);
export const render = (c) => `<ul>${c.map((i) => `<li>${i.n} x${i.q}</li>`).join('')}</ul><b>${total(c).toFixed(2)}</b>`;
// planted: the discount is applied twice
export const discount = (t, d) => t * (1 - d) * (1 - d);
