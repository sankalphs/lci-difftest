import assert from "node:assert";
import { execFileSync } from "node:child_process";
import { test } from "node:test";
test("strict env mode: BUILD_NAME is not in the env of the test task", () => assert.equal(process.env.BUILD_NAME, undefined));
test("needs the workspace dependency only", async () => assert.equal((await import("@repo/math")).add(1, 2), 3));
test("git", () => assert.match(String(execFileSync("git", ["rev-parse", "HEAD"])), /^[0-9a-f]{40}/));
