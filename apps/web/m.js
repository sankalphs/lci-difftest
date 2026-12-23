const { newer } = require("@np/lib");
if (process.env.MS) require("ms");
console.log("DIFF::app=" + newer("2.0.0", "1.0.0"));
