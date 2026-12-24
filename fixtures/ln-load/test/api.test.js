const t = require("node:test"), a = require("node:assert");
t("level", () => a.equal(require("../src/level").level(), "debug"));
