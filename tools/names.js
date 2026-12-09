// node names.js <tag> <name>...: exact spellings in process.env (keys are as in the env block).
const [tag, ...names] = process.argv.slice(2);
for (const n of names) {
  const hits = Object.keys(process.env).filter((k) => k.toLowerCase() === n.toLowerCase()).sort();
  const parts = hits.map((k) => {
    const v = process.env[k];
    const c = v === 'ucuser' ? 'user' : v === '' ? 'empty' : /^[A-Za-z0-9]{1,8}$/.test(v) ? v : 'other';
    return `${k}:${c}`;
  });
  console.log(`DIFF::${tag}_${n.toLowerCase()}=${parts.join(',') || 'unset'}`);
}
