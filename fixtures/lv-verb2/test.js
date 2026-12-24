const http = require('http'), fs = require('fs');
const get = (p) => new Promise((ok) => { http.get({ host: '127.0.0.1', port: 38517, path: p }, (r) => { let d = ''; r.on('data', (c) => (d += c)); r.on('end', () => ok(d)); }).on('error', () => ok('')); });
(async () => {
  let d = '';
  for (let i = 0; i < 20 && !d; i++) { d = await get('/'); if (!d) await new Promise((r) => setTimeout(r, 150)); }
  if (d) await get('/quit');
  const n = fs.existsSync('dist') ? fs.readdirSync('dist').sort().join(' ') : '';
  fs.mkdirSync('output/test', { recursive: true }); fs.writeFileSync('output/test/code-coverage.html', 'x');
  console.log('test ok; server: ' + (d || 'none') + '; dist: ' + n);
})();
