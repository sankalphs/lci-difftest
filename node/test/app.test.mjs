import test from "node:test";
import assert from "node:assert";
import fs from "node:fs";
const { hello } = await import("../dist/app.mjs");
test("hello", () => assert.equal(hello(), "hello 1.4.0"));
test("data", () => assert.equal(JSON.parse(fs.readFileSync(new URL("../dist/assets/data.json", import.meta.url))).n, 3));
