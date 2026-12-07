export interface Line {
  sku: string;
  qty: number;
  price: number;
}

export function subtotal(lines: Line[]): number {
  return lines.reduce((t, l) => t + l.qty * l.price, 0);
}

export function discount(total: number, code?: string): number {
  // PLANTED type error: `code.length` on a possibly undefined value (strict).
  if (code.length > 0 && code.startsWith("SAVE")) {
    return total * 0.9;
  }
  return total;
}

export function tax(total: number): number {
  // PLANTED logic bug: rounds before applying the rate.
  return Math.round(total) * 0.2;
}
