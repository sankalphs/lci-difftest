import assert from "node:assert";
import { test } from "node:test";
import { add } from "./dist/index.js"; // planted bug: test needs the own build, turbo runs only ^build
test("add", () => assert.equal(add(1, 2), 3));
