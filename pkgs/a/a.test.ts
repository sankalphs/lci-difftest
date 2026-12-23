import { test, expect } from "bun:test";
import semver from "semver";
test("gt", () => expect(semver.gt("1.10.0", "1.9.0")).toBe(true));
