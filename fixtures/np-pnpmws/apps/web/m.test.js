const t = require("node:test");
t("undeclared", () => require("semver")); // planted bug: semver is not a dependency of web
