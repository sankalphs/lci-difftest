const rows = require("./rows.csv");
test("rows", () => expect(rows).toEqual([["Ada", "7"], ["Bob", "5"]]));
