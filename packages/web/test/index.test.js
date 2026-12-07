import { test } from "node:test";
import assert from "node:assert/strict";
import { badge } from "../src/index.js";

test("badge", () => {
  assert.equal(badge("My Project", 42.4), "my-project:42%");
});
