import { createRequire } from "node:module";
import { expect, test } from "vitest";
test("the built package", () => expect(createRequire(import.meta.url)("../dist/index.cjs").slug("A b")).toBe("a-b"));
