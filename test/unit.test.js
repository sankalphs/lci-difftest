const t = require("node:test"), a = require("node:assert");
t("add", () => a.equal(require("../src/add").add(2, 3), 5));
