// The results service with protobuf bodies: cache round trip, artifact round trip, odd requests.
const root = process.env.ACTIONS_RESULTS_URL.replace(/\/$/, ''), tok = process.env.ACTIONS_RUNTIME_TOKEN
const vi = n => { n = BigInt(n); const o = []; do { let b = Number(n & 127n); n >>= 7n; o.push(n ? b | 128 : b) } while (n); return Buffer.from(o) }
const S = (f, s) => { const b = Buffer.isBuffer(s) ? s : Buffer.from(s); return Buffer.concat([vi(f << 3 | 2), vi(b.length), b]) }
const I = (f, n) => Buffer.concat([vi(f << 3), vi(n)])
const dec = b => { const o = {}; let i = 0; const rv = () => { let r = 0n, s = 0n; for (;;) { const c = b[i++]; r |= BigInt(c & 127) << s; s += 7n; if (!(c & 128)) return r } }
  while (i < b.length) { const t = Number(rv()), f = t >> 3; let v; if ((t & 7) === 0) v = rv(); else if ((t & 7) === 2) { const n = Number(rv()); v = b.subarray(i, i += n) } else throw Error('wire ' + t); (o[f] ??= []).push(v) } return o }
const call = async (svc, m, body, ct = 'application/protobuf', extra = {}) => {
  const r = await fetch(`${root}/twirp/github.actions.results.api.v1.${svc}/${m}`, { method: 'POST', body, headers: { 'content-type': ct, authorization: 'Bearer ' + tok, ...extra } })
  const b = Buffer.from(await r.arrayBuffer()); return { s: r.status, ct: r.headers.get('content-type'), b }
}
const fmt = r => { if (r.s !== 200 || /json/.test(r.ct)) { let t = r.b.toString(); try { t = 'code=' + JSON.parse(t).code } catch { t = 'text' } return `${r.s} ${r.ct} ${t}` }
  return `${r.s} ${r.ct} ` + Object.entries(dec(r.b)).map(([f, v]) => f + ':' + v.map(x => typeof x === 'bigint' ? (x > 1n ? 'n' : x) : /^https?:/.test(x) ? 'url' : x.length + 'b').join(',')).join(' ') }
const show = async (k, p) => { try { console.log(`DIFF::${k}=${await p()}`) } catch (e) { console.log(`DIFF::${k}=ERR ${e.message}`) } }
;(async () => {
  const C = 'CacheService', A = 'ArtifactService', id = process.env.GITHUB_RUN_ID, key = 'lp-pb-' + id, v = 'ef'.repeat(32)
  const get = (k, ...rk) => Buffer.concat([S(2, k), ...rk.map(x => S(3, x)), S(4, v)])
  await show('miss', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', get(key))))
  let up; await show('create', async () => { const r = await call(C, 'CreateCacheEntry', Buffer.concat([S(2, key), S(3, v)])); up = dec(r.b)[2]?.[0].toString(); return fmt(r) })
  await show('again', async () => fmt(await call(C, 'CreateCacheEntry', Buffer.concat([S(2, key), S(3, v)]))))
  await show('put', async () => (await fetch(up, { method: 'PUT', body: 'hello', headers: { 'x-ms-blob-type': 'BlockBlob' } })).status)
  await show('final', async () => fmt(await call(C, 'FinalizeCacheEntryUpload', Buffer.concat([S(2, key), I(3, 5), S(4, v)]))))
  await show('hit', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', get(key))))
  await show('prefix', async () => { const r = await call(C, 'GetCacheEntryDownloadURL', get('lp-none', 'x-', key.slice(0, -2))); return fmt(r) + ' ' + (dec(r.b)[3]?.[0].toString() === key) })
  await show('unknown', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', Buffer.concat([I(20, 7), get(key), S(33, 'x')]))))
  await show('bad', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', Buffer.from([0x12, 0x50, 1]))))
  await show('empty', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', Buffer.alloc(0))))
  await show('charset', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', JSON.stringify({ key, version: v }), 'application/json; charset=utf-8')))
  await show('pbparam', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', get(key), 'application/protobuf; x=1')))
  await show('caps', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', get(key), 'Application/Protobuf')))
  await show('xproto', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', get(key), 'application/x-protobuf')))
  await show('plain', async () => fmt(await call(C, 'GetCacheEntryDownloadURL', JSON.stringify({ key, version: v }), 'text/plain')))
  await show('nomethod', async () => fmt(await call(C, 'Nope', get(key))))
  // artifact: a zip with one stored file
  const [, run, job] = JSON.parse(Buffer.from(tok.split('.')[1], 'base64url')).scp.split(' ').find(x => x.startsWith('Actions.Results:')).split(':')
  const ids = Buffer.concat([S(1, run), S(2, job)])
  await show('acreate', async () => { const r = await call(A, 'CreateArtifact', Buffer.concat([ids, S(3, 'pb-art'), I(5, 4)])); up = dec(r.b)[2]?.[0].toString(); return fmt(r) })
  const zip = Buffer.from('UEsFBgAAAAAAAAAAAAAAAAAAAAAAAA==', 'base64')
  await show('aput', async () => (await fetch(up, { method: 'PUT', body: zip, headers: { 'x-ms-blob-type': 'BlockBlob' } })).status)
  await show('afinal', async () => fmt(await call(A, 'FinalizeArtifact', Buffer.concat([ids, S(3, 'pb-art'), I(4, zip.length), S(5, S(1, 'sha256:' + require('crypto').createHash('sha256').update(zip).digest('hex')))]))))
  const list = r => r.s === 200 ? `${r.s} ` + (dec(r.b)[1] || []).map(x => { const d = dec(x); return Object.keys(d) + ' ' + d[4] + ' size=' + d[5] }).join('|') : fmt(r)
  await show('alist', async () => list(await call(A, 'ListArtifacts', ids)))
  await show('afilter', async () => list(await call(A, 'ListArtifacts', Buffer.concat([ids, S(3, S(1, 'pb-art'))]))))
  await show('afilter0', async () => list(await call(A, 'ListArtifacts', Buffer.concat([ids, S(3, S(1, 'none'))]))))
  await show('aurl', async () => fmt(await call(A, 'GetSignedArtifactURL', Buffer.concat([ids, S(3, 'pb-art')]))))
  await show('adel', async () => fmt(await call(A, 'DeleteArtifact', Buffer.concat([ids, S(3, 'pb-art')]))))
  await show('alist2', async () => list(await call(A, 'ListArtifacts', ids)))
})()
