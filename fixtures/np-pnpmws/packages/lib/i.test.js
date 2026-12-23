const t = require("node:test"), a = require("node:assert");
t("newer", () => a.ok(require("./i.js").newer("1.10.0", "1.9.0")));
