// changesets-style check: every package that depends on @zn/core must accept its version.
// PLANTED: core.VERSION constant drifts from nothing; web pins workspace:^ (fine). The red is
// that src VERSION must equal package.json version for every package that exports VERSION.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
let bad = 0;
for (const p of readdirSync("packages").sort()) {
  const pkg = JSON.parse(readFileSync(join("packages", p, "package.json"), "utf8"));
  const src = readFileSync(join("packages", p, "src", "index.js"), "utf8");
  const m = src.match(/VERSION = "([^"]+)"/);
  if (m && m[1] !== pkg.version) {
    bad++;
    console.log(`::warning file=packages/${p}/src/index.js,title=version drift::${pkg.name} ${pkg.version} != ${m[1]}`);
  }
  console.log(`${pkg.name}: ${pkg.version}`);
}
console.log(`DIFF::drift=${bad}`);
