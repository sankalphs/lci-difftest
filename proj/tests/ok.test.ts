import { expect, test } from "bun:test";
const { add } = require("uvlib");
test("adds", () => {
  expect(add(2, 2)).toBe(4);
});
