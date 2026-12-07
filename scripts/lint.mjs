import { readdirSync, readFileSync } from 'node:fs';
let bad = 0;
for (const p of readdirSync('packages')) {
  const src = readFileSync(`packages/${p}/index.js`, 'utf8');
  if (/\bvar\b/.test(src)) { console.error(`packages/${p}/index.js: no var`); bad++; }
}
console.log(`lint: ${bad} problems`);
process.exit(bad ? 1 : 0);
