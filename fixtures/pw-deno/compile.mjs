import fs from 'node:fs';
import { createRequire } from 'node:module';
const solc = createRequire(import.meta.url)('solc');
const src = 'src/Vault.sol';
const out = JSON.parse(solc.compile(JSON.stringify({
  language: 'Solidity', sources: { [src]: { content: fs.readFileSync(src, 'utf8') } },
  settings: { outputSelection: { '*': { '*': ['abi', 'evm.bytecode.object'] } }, optimizer: { enabled: process.env.OPT === '1' } },
})));
let bad = 0;
for (const e of out.errors ?? []) {
  const pre = fs.readFileSync(src, 'utf8').slice(0, e.sourceLocation?.start ?? 0);
  console.log(`::${e.severity} file=${src},line=${pre.split('\n').length},title=${e.type} ${e.errorCode}::${e.message.replaceAll('%', '%25').replaceAll('\n', '%0A')}`);
  bad++;
}
fs.mkdirSync('artifacts', { recursive: true });
const v = out.contracts[src].Vault;
fs.writeFileSync('artifacts/Vault.json', JSON.stringify(v.abi, null, 1));
fs.appendFileSync(process.env.GITHUB_OUTPUT, `abi=${JSON.stringify(v.abi.map((x) => x.name ?? x.type))}\nwarnings=${bad}\n`);
if (process.argv.includes('--deny-warnings') && bad) process.exitCode = 2;
