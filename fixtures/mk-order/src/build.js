// Writes dist/bundle.js and dist/manifest.json.
const fs = require("fs");
fs.mkdirSync("dist", { recursive: true });
fs.writeFileSync("dist/bundle.js", "exports.add = (a, b) => a + b;\n");
fs.writeFileSync("dist/manifest.json", JSON.stringify({ version: "1.4.0" }));
