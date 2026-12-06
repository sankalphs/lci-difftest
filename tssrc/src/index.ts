export function total(xs: number[]): number {
  let sum: number = 0;
  for (const x of xs) sum += x;
  // planted bug: wrong type
  const label: number = "total";
  return sum + label;
}
