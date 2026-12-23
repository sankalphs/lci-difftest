export function fib(n: number): bigint {
  let a = 0n, b = 1n;
  for (let i = 0; i < n; i++) [a, b] = [b, a + b];
  return a;
}
if (import.meta.url === `file://${process.argv[1]}`) {
  for (const n of [0, 1, 10, 50]) console.log(`${n} ${fib(n)}`);
}
