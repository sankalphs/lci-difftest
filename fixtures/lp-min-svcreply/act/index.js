// What @actions/cache and @actions/artifact get from the results service (JSON, as the toolkit sends it).
const root = process.env.ACTIONS_RESULTS_URL.replace(/\/$/, ''), tok = process.env.ACTIONS_RUNTIME_TOKEN
const call = async (svc, m, body) => {
  const r = await fetch(`${root}/twirp/github.actions.results.api.v1.${svc}/${m}`, { method: 'POST', body: JSON.stringify(body), headers: { 'content-type': 'application/json', authorization: 'Bearer ' + tok } })
  return [r.status, await r.json()]
}
const put = (u, body) => fetch(u, { method: 'PUT', body, headers: { 'x-ms-blob-type': 'BlockBlob' } })
;(async () => {
  const key = 'lp-svc-' + process.env.GITHUB_RUN_ID, version = 'ab'.repeat(32), C = 'CacheService', A = 'ArtifactService'
  const [s1, c] = await call(C, 'CreateCacheEntry', { key, version })
  await put(c.signed_upload_url, 'hello'); await call(C, 'FinalizeCacheEntryUpload', { key, version, size_bytes: '5' })
  const [s2, d] = await call(C, 'CreateCacheEntry', { key, version })
  console.log(`DIFF::create=${s1} ${c.ok}`); console.log(`DIFF::again=${s2} ok=${d.ok} code=${d.code}`)
  const [, workflow_run_backend_id, workflow_job_run_backend_id] = JSON.parse(Buffer.from(tok.split('.')[1], 'base64url')).scp.split(' ').find(x => x.startsWith('Actions.Results:')).split(':')
  const ids = { workflow_run_backend_id, workflow_job_run_backend_id }
  const zip = Buffer.from('UEsDBBQAAAAIAAAAIVwD2jiaCwAAAOgDAAAFAAAAYS50eHRLTBwFo2AUDHcAAFBLAQIUAxQAAAAIAAAAIVwD2jiaCwAAAOgDAAAFAAAAAAAAAAAAAACAAQAAAABhLnR4dFBLBQYAAAAAAQABADMAAAAuAAAAAAA=', 'base64') // a.txt with 1000 bytes; the zip has 119 bytes
  const hash = 'sha256:' + require('crypto').createHash('sha256').update(zip).digest('hex')
  const [, a] = await call(A, 'CreateArtifact', { ...ids, name: 'art', version: 4 })
  await put(a.signed_upload_url, zip); await call(A, 'FinalizeArtifact', { ...ids, name: 'art', size: String(zip.length), hash })
  const [, l] = await call(A, 'ListArtifacts', ids), x = l.artifacts.find(a => a.name === 'art')
  console.log(`DIFF::size=${x.size}`); console.log(`DIFF::digest=${x.digest === hash}`); console.log('DIFF::fields=' + Object.keys(x).sort())
})()
