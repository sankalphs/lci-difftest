import http from 'node:http'; let n = 0; setInterval(() => console.log('tick ' + n++ + ' ' + 'x'.repeat(200)), 5);
http.createServer((q, r) => r.end('ok')).listen(8200);
