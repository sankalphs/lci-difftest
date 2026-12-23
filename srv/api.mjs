import http from 'node:http';
import fs from 'node:fs';
const port = Number(process.argv[2]);
const s = http.createServer((q, r) => {
  const u = new URL(q.url, 'http://x');
  console.log(`api ${u.pathname}`);
  if (u.pathname === '/add') r.end(String(Number(u.searchParams.get('a')) + Number(u.searchParams.get('b'))));
  else if (u.pathname === '/sub') r.end(String(Number(u.searchParams.get('a')) + Number(u.searchParams.get('b')))); // planted bug
  else { r.statusCode = 404; r.end('no'); }
}).listen(port, '127.0.0.1', () => console.log('::notice file=srv/api.mjs,line=3::api up'));
process.on('SIGINT', () => { console.log('api bye'); fs.writeFileSync('api.done', 'x'); s.close(); process.exit(0); });
