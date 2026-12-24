const j = async (u, o = {}) => { const r = await fetch(u, o); return [r.status, await r.text()] }
const M = process.env.MEILI, W = process.env.WM, P = process.env.MAIL
const H = { 'content-type': 'application/json', authorization: 'Bearer ' + process.env.KEY }
console.log('DIFF::meili.nokey=' + (await j(M + '/indexes'))[0])
const t = JSON.parse((await j(M + '/indexes/books/documents', { method: 'POST', headers: H, body: JSON.stringify([{ id: 1, t: 'Dune' }, { id: 2, t: 'Emma' }]) }))[1])
for (;;) { const s = JSON.parse((await j(M + '/tasks/' + t.taskUid, { headers: H }))[1]).status; if (s === 'succeeded') break; if (s === 'failed') process.exit(3); await new Promise(r => setTimeout(r, 200)) }
console.log('DIFF::meili.hits=' + JSON.parse((await j(M + '/indexes/books/search', { method: 'POST', headers: H, body: '{"q":"dnue"}' }))[1]).hits.length)
console.log('DIFF::wm.map=' + (await j(W + '/__admin/mappings', { method: 'POST', body: '{"request":{"method":"GET","url":"/u"},"response":{"status":418,"body":"tea"}}' }))[0])
console.log('DIFF::wm.get=' + (await j(W + '/u')).join())
console.log('DIFF::mail=' + JSON.parse((await j(P + '/api/v1/messages'))[1]).total)
if ((await j(W + '/u'))[0] !== 200) { console.error('planted'); process.exit(4) }
