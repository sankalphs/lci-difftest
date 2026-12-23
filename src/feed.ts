export interface Item {
  id: string;
  at: number;
}

/** BUG: sorts as text, so 10 comes before 9 */
export function newest(items: Item[]): Item[] {
  return [...items].sort((a, b) => String(b.at) < String(a.at) ? -1 : 1);
}

export function day(ms: number, tz?: string): string {
  return new Date(ms).toLocaleDateString("en-CA", { timeZone: tz })
}

export function parse(s: string): Item[] {
  const x: any = JSON.parse(s);
  return x.items;
}
