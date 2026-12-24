// PORT=0: any free port
const port = Number(process.env.PORT ?? 38617)
require('http').createServer((req, res) => res.end('DIFF::server=ok\n')).listen(port)
