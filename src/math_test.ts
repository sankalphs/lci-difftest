import { add } from "./math.ts";

Deno.test("add works", () => {
  if (add(2, 3) !== 5) throw new Error("add broken");
});
