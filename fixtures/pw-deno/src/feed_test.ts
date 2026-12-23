import { day, newest, parse } from "./feed.ts";

function eq(a: unknown, b: unknown) {
  if (JSON.stringify(a) !== JSON.stringify(b)) {
    throw new Error(`${JSON.stringify(a)} != ${JSON.stringify(b)}`);
  }
}

Deno.test("newest first", () => {
  eq(newest([{ id: "a", at: 9 }, { id: "b", at: 10 }]).map((i) => i.id), ["b", "a"]);
});

Deno.test("day uses the zone", () => eq(day(1704067200000), "2024-01-01"));

Deno.test("parse", () => eq(parse('{"items":[]}'), []));

Deno.test("runs in CI", () => eq(Deno.env.get("CI"), "true"));

Deno.test("no colour", () => eq(Deno.noColor, false));

Deno.test("no network permission", async () => {
  const s = await Deno.permissions.query({ name: "net" });
  eq(s.state, "prompt");
});

Deno.test("leaks a timer", () => {
  if (Deno.env.get("LEAK")) setTimeout(() => {}, 10);
});
