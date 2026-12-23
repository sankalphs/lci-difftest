const s = require("semver");
exports.newer = (a, b) => s.gt(a, b);
