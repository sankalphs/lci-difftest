const http = require('http'), P = require('http-proxy').createProxyServer({ xfwd: true, proxyTimeout: 800 }); const d = process.env.SOCKDIR || '.';
P.on('error', (e, q, r) => { r.statusCode = 502; r.end(e.code); });
http.createServer((q, r) => { const m = q.url.match(/^\/([ab])(\/.*)/); if (!m) { r.statusCode = 404; return r.end(); } q.url = m[2]; P.web(q, r, { target: { socketPath: `${d}/${m[1]}.sock` } }); }).listen(9080, () => console.log('edge up'));
