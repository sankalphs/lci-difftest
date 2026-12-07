import { test } from "node:test";
import assert from "node:assert/strict";
import { slugify, clamp } from "../src/index.js";

test("slugify", () => {
  assert.equal(slugify("  Hello, World! "), "hello-world");
});

test("clamp", () => {
  assert.equal(clamp(5, 0, 3), 3);
  assert.equal(clamp(-1, 0, 3), 0);
});
