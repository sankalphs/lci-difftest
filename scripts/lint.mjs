import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

let problems = 0;
for (const dir of ["src", "test", "scripts"]) {
  for (const f of readdirSync(dir)) {
    const text = readFileSync(join(dir, f), "utf8");
    text.split("\n").forEach((line, i) => {
      if (/\s+$/.test(line) || line.includes("\t")) {
        console.log(`${dir}/${f}:${i + 1}: whitespace`);
        problems++;
      }
    });
  }
}
console.log(`DIFF::lint_problems=${problems}`);
process.exit(problems ? 1 : 0);
