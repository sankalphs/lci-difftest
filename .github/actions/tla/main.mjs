import fs from 'node:fs';
const mode = process.env.INPUT_MODE;
const out = (k, v) => fs.appendFileSync(process.env.GITHUB_OUTPUT, `${k}=${v}\n`);
if (mode === 'ok') {
  await new Promise((r) => setTimeout(r, 300));
  out('r', 'awaited');
  console.log(`DIFF::tla.${mode}=done`);
} else if (mode === 'never') {
  out('r', 'before');
  console.log(`DIFF::tla.${mode}=before`);
  await new Promise(() => {});
  console.log(`DIFF::tla.${mode}=after`);
} else if (mode === 'reject') {
  out('r', 'before');
  await Promise.reject(new Error('ul-tla-reject'));
} else if (mode === 'exitcode') {
  process.exitCode = 6;
  await new Promise(() => {});
}
