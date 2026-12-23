const t = require("node:test"), a = require("assert"); t("id", () => a.equal(require("../src/id.js").id(1), 2));
