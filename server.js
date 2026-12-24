const s = require('http').createServer((q, r) => { r.end('served'); if (q.url === '/quit') { console.log('server quits'); setTimeout(() => process.exit(0), 50); } });
s.listen(38517, '127.0.0.1');
setTimeout(() => process.exit(3), 40000);
