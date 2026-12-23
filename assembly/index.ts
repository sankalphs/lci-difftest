export function gcd(a: i32, b: i32): i32 {
  while (b != 0) {
    const t = a % b;
    a = b;
    b = t;
  }
  return a;
}
export function join(a: string, b: string): string { return a + "-" + b; }
export function at(xs: Int32Array, i: i32): i32 { return xs[i]; }
export function div(a: i32, b: i32): i32 { return a / b; }
