import { test } from "node:test";
import assert from "node:assert/strict";
import { slug } from "../src/slug.ts";

test("slug basic", () => {
  assert.equal(slug("  Hello World "), "hello-world");
});

test("slug symbols", () => {
  assert.equal(slug("a__b!!c"), "a-b-c");
});
