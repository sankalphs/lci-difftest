import fs from "node:fs";
fs.mkdirSync("gen", {recursive: true}); fs.mkdirSync("dist/assets", {recursive: true});
fs.writeFileSync("gen/version.mjs", `export default "${fs.readFileSync("VERSION", "utf8").trim()}";\n`);
fs.writeFileSync("dist/app.mjs", `import v from "../gen/version.mjs";\nexport const hello = () => "hello " + v;\n`);
fs.writeFileSync("dist/app.mjs.map", "{}");
fs.writeFileSync("dist/assets/data.json", `{"n": 3}`);
