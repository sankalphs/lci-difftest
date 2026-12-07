// Copy src/ to dist/ and write a build stamp (stand-in for tsc/tsup).
import { cpSync, mkdirSync, writeFileSync, readFileSync } from "node:fs";
const pkg = JSON.parse(readFileSync("package.json", "utf8"));
mkdirSync("dist", { recursive: true });
cpSync("src", "dist", { recursive: true });
writeFileSync("dist/BUILD", `${pkg.name}@${pkg.version}\n`);
console.log(`built ${pkg.name}@${pkg.version}`);
