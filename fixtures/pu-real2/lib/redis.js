const net = require('net');
// minimal RESP client
class Redis {
  constructor(url) { const u = new URL(url); this.h = u.hostname; this.p = +u.port || 6379; this.buf = ''; this.q = []; }
  connect() { return new Promise((ok, no) => { this.s = net.connect(this.p, this.h, ok); this.s.on('error', no); this.s.on('data', d => { this.buf += d; this.drain(); }); }); }
  parse(i) {
    const e = this.buf.indexOf('\r\n', i); if (e < 0) return null;
    const t = this.buf[i], v = this.buf.slice(i + 1, e);
    if (t === '+' || t === '-') return [v, e + 2]; if (t === ':') return [+v, e + 2];
    if (t === '$') { const n = +v; if (n < 0) return [null, e + 2]; if (this.buf.length < e + 4 + n) return null; return [this.buf.slice(e + 2, e + 2 + n), e + 4 + n]; }
    let p = e + 2; const out = []; for (let k = 0; k < +v; k++) { const r = this.parse(p); if (!r) return null; out.push(r[0]); p = r[1]; } return [+v < 0 ? null : out, p];
  }
  drain() { let r; while (this.q.length && (r = this.parse(0))) { this.buf = this.buf.slice(r[1]); this.q.shift()(r[0]); } }
  cmd(...a) { return new Promise(ok => { this.q.push(ok); this.s.write(`*${a.length}\r\n` + a.map(x => `$${Buffer.byteLength(String(x))}\r\n${x}\r\n`).join('')); }); }
  close() { this.s.end(); }
}
module.exports = Redis;
