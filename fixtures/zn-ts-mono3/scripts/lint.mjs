// Tiny lint: flag `console.log` in package sources, as GitHub annotations.
// PLANTED: none in sources, so lint passes. check-versions.mjs carries the red.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
let bad = 0;
for (const p of readdirSync("packages").sort()) {
  const dir = join("packages", p, "src");
  for (const f of readdirSync(dir)) {
    const lines = readFileSync(join(dir, f), "utf8").split("\n");
    lines.forEach((l, i) => {
      if (l.includes("console.log")) {
        bad++;
        console.log(`::error file=packages/${p}/src/${f},line=${i + 1},title=no-console::console.log in library code`);
      }
    });
  }
}
console.log(`lint: ${bad} problem(s)`);
process.exit(bad ? 1 : 0);
