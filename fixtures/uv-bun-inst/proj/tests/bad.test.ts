import { expect, test } from "bun:test";
const { add } = require("uvlib");
test("planted failure", () => {
  expect(add(2, 2)).toBe(5);
});
