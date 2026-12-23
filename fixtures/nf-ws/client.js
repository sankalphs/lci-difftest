const WebSocket = require('ws'); const [, , url, msg] = process.argv;
const s = new WebSocket(url); s.on('open', () => s.send(msg.startsWith('big') ? 'x'.repeat(5000) : msg));
s.on('message', (m) => { console.log('DIFF::reply=' + m); s.close(); }); s.on('close', (c) => { console.log('DIFF::close=' + c); process.exit(c === 1005 || c === 1000 ? 0 : 3); });
s.on('error', (e) => { console.log('DIFF::err=' + (e.code || e.message)); process.exit(4); });
