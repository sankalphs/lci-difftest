const t = await (await fetch('http://localhost:5317/')).text();
if (!t.includes('Total: 42')) { console.error('expected Total: 42, got', t.match(/<h1>.*<\/h1>/)?.[0]); process.exit(1); }
console.log('e2e ok');
