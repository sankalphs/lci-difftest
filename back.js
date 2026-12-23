const http = require('http'), fs = require('fs'), n = process.argv[2]; const sock = (process.env.SOCKDIR || '.') + `/${n}.sock`;
http.createServer((q, r) => { if (q.url.startsWith('/slow')) return; r.setHeader('x-back', n); r.end(JSON.stringify({ n, url: q.url, xff: !!q.headers['x-forwarded-for'], host: q.headers.host })); }).listen(sock, () => console.log(n, 'on', sock.length > 107 ? 'LONG' : 'ok'));
process.on('SIGINT', () => process.exit(0)); process.on('SIGTERM', () => process.exit(0));
