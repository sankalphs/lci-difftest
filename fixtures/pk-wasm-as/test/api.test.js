import assert from "node:assert/strict";
import { test } from "node:test";
import { at, div, gcd, join } from "../build/debug.js";
test("gcd", () => assert.equal(gcd(48, 18), 6));
test("strings cross the border", () => assert.equal(join("é", "✓"), "é-✓"));
test("bounds trap", () => assert.throws(() => at(new Int32Array([1]), 3), /Index out of range/));
test("planted: division by zero", { skip: !process.env.PLANTED }, () => assert.equal(div(1, 0), 0));
test("event loop", async () => { await new Promise((r) => setTimeout(r, 5)); });
