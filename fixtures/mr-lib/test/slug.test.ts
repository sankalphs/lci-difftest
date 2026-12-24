import { expect, test } from "vitest";
import { slug } from "../src/index";
test("slug", () => expect(slug("Hello World")).toBe("hello-world"));
test("inline", () => expect(slug("A  b")).toMatchInlineSnapshot());
