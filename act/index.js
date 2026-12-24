const base = process.env.ACTIONS_RESULTS_URL.replace(/\/$/, '') + '/twirp/github.actions.results.api.v1.CacheService/'
const call = async (m, b) => {
  const r = await fetch(base + m, { method: 'POST', body: JSON.stringify(b), headers: { 'content-type': 'application/json', authorization: 'Bearer ' + process.env.ACTIONS_RUNTIME_TOKEN } })
  return [r.status, await r.json()]
}
const show = async (k, p) => { try { console.log(`DIFF::${k}=${await p()}`) } catch (e) { console.log(`DIFF::${k}=${e.message} ${e.cause?.code ?? ''}`) } }
;(async () => {
  const key = 'lp-range-' + process.env.GITHUB_RUN_ID, version = 'cd'.repeat(32)
  const [, c] = await call('CreateCacheEntry', { key, version })
  await show('put', async () => (await fetch(c.signed_upload_url, { method: 'PUT', body: 'hello world', headers: { 'x-ms-blob-type': 'BlockBlob' } })).status)
  await show('final', async () => (await call('FinalizeCacheEntryUpload', { key, version, size_bytes: '11' }))[1].ok)
  const [, g] = await call('GetCacheEntryDownloadURL', { key, restore_keys: [], version })
  const url = g.signed_download_url
  const q = (k, headers, method = 'GET') => show(k, async () => { const r = await fetch(url, { method, headers }); const t = await r.text(); return `${r.status} cr=${r.headers.get('content-range')} cl=${r.headers.get('content-length')} body=${t.length > 11 ? t.replace(/^\uFEFF/, '').slice(0, 60).replace(/\s+/g, ' ') : t}` })
  await q('open', { range: 'bytes=6-' }); await q('part', { range: 'bytes=0-3' }); await q('past', { range: 'bytes=6-100' }); await q('none', { range: 'bytes=11-' }); await q('far', { range: 'bytes=20-30' })
  await q('suffix', { range: 'bytes=-5' }); await q('multi', { range: 'bytes=0-1,3-4' }); await q('rev', { range: 'bytes=5-2' }); await q('unit', { range: 'lines=1-2' }); await q('caps', { range: 'Bytes=0-3' }); await q('sp', { range: 'bytes= 0-3' })
  await q('both', { range: 'bytes=0-1', 'x-ms-range': 'bytes=4-6' }); await q('xsuffix', { 'x-ms-range': 'bytes=-5' }); await q('xpast', { 'x-ms-range': 'bytes=11-12' })
  await q('head', {}, 'HEAD'); await q('headrange', { range: 'bytes=0-3' }, 'HEAD'); await q('plain', {})
  await show('del', async () => (await fetch(url, { method: 'DELETE' })).status >= 400)
})()
