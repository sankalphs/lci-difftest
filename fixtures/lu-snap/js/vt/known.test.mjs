import {expect, test} from "vitest";
test("a", () => expect({a: 1}).toMatchSnapshot());
