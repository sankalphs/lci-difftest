// Print a matrix of the workspaces with a fake "changed" rule; write it with the heredoc form.
import { appendFileSync, readdirSync, readFileSync } from "node:fs";
const pkgs = readdirSync("packages")
  .map((d) => ({ dir: `packages/${d}`, ...JSON.parse(readFileSync(`packages/${d}/package.json`, "utf8")) }))
  .filter((p) => !p.private)
  .map((p) => ({ name: p.name, dir: p.dir, version: p.version, major: Number(p.version.split(".")[0]), tz: p.name.endsWith("core") ? ["UTC", "Asia/Tokyo"] : ["UTC"] }));
const matrix = { pkg: pkgs.map(({ tz, ...p }) => p), node: [20, 22], exclude: [{ pkg: { name: "@mono/cli", dir: "packages/cli", version: "0.3.1", major: 0 }, node: 20 }] };
appendFileSync(process.env.GITHUB_OUTPUT, `matrix<<EOF_${process.pid}\n${JSON.stringify(matrix, null, 2)}\nEOF_${process.pid}\nany=${pkgs.length > 0}\nnames=${pkgs.map((p) => p.name)}\n`);
