export function sum(xs: number[]): number {
  return xs.reduce((a, b) => a + b, 0);
}

if (import.meta.main) {
  console.log(`DIFF::bun_main=${sum([1, 2, 3])}`);
  console.log(`DIFF::bun_ci=${process.env.CI ?? 'unset'}`);
  console.log(`DIFF::bun_node_env=${process.env.NODE_ENV ?? 'unset'}`);
}
