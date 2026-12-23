import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
const bin = fileURLToPath(new URL("../dist/main.js", import.meta.url));
const run = (o) => spawnSync(process.execPath, [bin], { input: JSON.stringify(o), encoding: "utf8" });
test("reads stdin", () => {
  assert.equal(run([{ id: "x", deps: [] }]).stdout, "x\n");
});
test("cycle exits 4", () => {
  assert.equal(run([{ id: "x", deps: ["x"] }]).status, 4);
});
test("planted: exit code of bad JSON is 2", () => {
  assert.equal(spawnSync(process.execPath, [bin], { input: "{" }).status, 2);
});
