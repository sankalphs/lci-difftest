import { statSync, readFileSync } from "node:fs";
const n = statSync("build/release.wasm").size;
console.log(`DIFF::size=${n} ${WebAssembly.validate(readFileSync("build/release.wasm"))}`);
if (n > Number(process.env.BUDGET ?? 1e9)) { console.log(`::error title=size budget::${n} > ${process.env.BUDGET}`); process.exitCode = 1; }
