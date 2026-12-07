import { test } from "node:test";
import assert from "node:assert/strict";
import { chunk, percent } from "../src/index.js";

test("percent", () => {
  assert.equal(percent(150), "100%");
});

test("chunk keeps the remainder", () => {
  assert.deepEqual(chunk([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]]);
});
