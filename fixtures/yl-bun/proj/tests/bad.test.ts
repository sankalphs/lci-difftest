import { expect, test } from "bun:test";
import { sum } from "../src/sum";

test("adds wrong", () => {
  expect(sum(2, 2)).toBe(5);
});

test("adds right", () => {
  expect(sum(2, 2)).toBe(4);
});
