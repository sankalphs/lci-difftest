const tag = process.env.INPUT_TAG || 'x';
const s = process.env.STATE_big || '';
console.log(`DIFF::${tag}_post=${s.length} z=${s.endsWith('Z')}`);
