export interface Task {
  id: string;
  deps: string[];
}

/** Topological order of tasks; throws on a cycle. */
export function order(tasks: Task[]): string[] {
  const byId = new Map(tasks.map((t) => [t.id, t]));
  const done = new Set<string>();
  const busy = new Set<string>();
  const out: string[] = [];
  const visit = (id: string): void => {
    if (done.has(id)) return;
    if (busy.has(id)) throw new Error(`cycle at ${id}`);
    busy.add(id);
    for (const d of byId.get(id)?.deps ?? []) visit(d);
    busy.delete(id);
    done.add(id);
    out.push(id);
  };
  for (const t of tasks) visit(t.id);
  return out;
}

export function day(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function never(x: number): string {
  if (x > 1000) {
    return "big";
  }
  return "small";
}
