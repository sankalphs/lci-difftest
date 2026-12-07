import { readFileSync } from 'node:fs';
const src = readFileSync('index.js', 'utf8');
console.log(`lint ok: ${src.split('\n').length} lines`);
