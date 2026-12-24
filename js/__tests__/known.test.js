test("a", () => expect({a: 1, d: new Date(0).toLocaleDateString()}).toMatchSnapshot());
