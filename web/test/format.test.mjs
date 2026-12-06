import { test } from "node:test";
import assert from "node:assert/strict";
import { price } from "../src/format.mjs";

test("price", () => {
  assert.equal(price(1999), "$19.99");
  assert.equal(price(5), "$0.05");
});
