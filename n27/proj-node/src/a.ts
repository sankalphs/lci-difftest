export function pick(m: Map<string, number>, k: string): number {
  return m.get(k);
}
export const n: string = pick(new Map(), "a");
