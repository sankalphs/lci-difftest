import { expect, test } from "bun:test";

const add = (a, b) => a - b; // planted bug

test("add", () => {
  expect(add(2, 2)).toBe(4);
});
