// Planted bug: pre-release versions sort after the release.
export function cmp(a, b) {
  const p = v => v.split(/[.-]/).map(x => (isNaN(x) ? x : Number(x)));
  const x = p(a), y = p(b);
  for (let i = 0; i < Math.max(x.length, y.length); i++) {
    if (x[i] === y[i]) continue;
    if (x[i] === undefined) return -1;
    if (y[i] === undefined) return 1;
    return x[i] < y[i] ? -1 : 1;
  }
  return 0;
}
