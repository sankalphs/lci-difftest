const { add } = require("../dist/bundle.js");
if (add(2, 3) !== 5) throw new Error("bad bundle");
console.log("DIFF::smoke=ok");
