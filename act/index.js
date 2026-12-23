const base = process.env.ACTIONS_RESULTS_URL.replace(/\/$/, '') + '/twirp/github.actions.results.api.v1.CacheService/'
const call = async (m, b) => {
  const r = await fetch(base + m, { method: 'POST', body: JSON.stringify(b), headers: { 'content-type': 'application/json', authorization: 'Bearer ' + process.env.ACTIONS_RUNTIME_TOKEN } })
  return [r.status, await r.json()]
}
const show = async (k, p) => { try { console.log(`DIFF::${k}=${await p()}`) } catch (e) { console.log(`DIFF::${k}=${e.message} ${e.cause?.code ?? ''}`) } }
;(async () => {
  const key = 'pk-range-' + process.env.GITHUB_RUN_ID, version = 'cd'.repeat(32)
  const [, c] = await call('CreateCacheEntry', { key, version })
  await show('put', async () => (await fetch(c.signed_upload_url, { method: 'PUT', body: 'hello world', headers: { 'x-ms-blob-type': 'BlockBlob' } })).status)
  await show('final', async () => (await call('FinalizeCacheEntryUpload', { key, version, size_bytes: '11' }))[1].ok)
  const [, g] = await call('GetCacheEntryDownloadURL', { key, restore_keys: [], version })
  await show('range', async () => { const r = await fetch(g.signed_download_url, { headers: { range: 'bytes=6-' } }); return `${r.status} ${r.headers.get('content-range')} ${await r.text()}` })
  await show('range2', async () => { const r = await fetch(g.signed_download_url, { headers: { 'x-ms-range': 'bytes=0-3' } }); return `${r.status} ${await r.text()}` })
  await show('head', async () => { const r = await fetch(g.signed_download_url, { method: 'HEAD' }); return `${r.status} ${r.headers.get('content-length')}` })
})()
