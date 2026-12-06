import { test } from "node:test";
import assert from "node:assert/strict";
import { slug } from "../src/slug.ts";

// planted: accents are dropped, not transliterated
test("slug accents", () => {
  assert.equal(slug("Café"), "cafe");
});
