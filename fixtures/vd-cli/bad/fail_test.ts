import { add } from "../src/math.ts";

Deno.test("planted failure", () => {
  const got = add(2, 2);
  if (got !== 5) throw new Error(`expected 5, got ${got}`);
});
