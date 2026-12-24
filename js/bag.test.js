let first;
const tag = (s) => (first ??= s);          // planted bug: hidden state
test("a", () => expect(tag("a")).toBe("a"));
test("b", () => expect(tag("b")).toBe("a"));
test("c", () => expect(tag("c")).toBe("a"));
