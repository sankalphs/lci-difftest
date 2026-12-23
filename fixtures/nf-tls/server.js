const https = require('https'), fs = require('fs'); const d = process.env.CERTS;
https.createServer({ key: fs.readFileSync(d + '/srv.key'), cert: fs.readFileSync(d + '/srv.crt'), ca: fs.readFileSync(d + '/ca.crt'), requestCert: true, rejectUnauthorized: false }, (q, r) => {
  const c = q.socket.getPeerCertificate(); r.end(`hello ${q.socket.authorized ? c.subject.CN : 'anon'}\n`);
}).listen(9443, '127.0.0.1', () => console.log('listening'));
