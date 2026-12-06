import { test } from "node:test";
import assert from "node:assert/strict";
import { slugify, truncate } from "../dist/index.js";

test("slugify basic", () => {
  assert.equal(slugify("Hello, World!"), "hello-world");
});
test("slugify accents", () => {
  assert.equal(slugify("Crème brûlée"), "creme-brulee");
});
test("slugify separator", () => {
  assert.equal(slugify("a b c", { separator: "_" }), "a_b_c");
});
test("truncate", () => {
  assert.equal(truncate("abcdef", 4), "abc\u2026");
});
