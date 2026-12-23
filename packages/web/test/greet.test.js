const t = require("node:test"), a = require("assert"); t("greet", () => a.equal(require("../src/index.js").greet("x"), "hi x"));
