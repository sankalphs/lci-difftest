import * as core from '@actions/core'
import * as github from '@actions/github'
import * as fs from 'node:fs'
const out = (n, v) => console.log(`DIFF::${process.env.K}.${n}=` + (typeof v === 'string' ? v : JSON.stringify(v)))
const tryit = async (n, f) => { try { out(n, (await f()) ?? 'undefined') } catch (e) { out(n, `${e.name}: ${e.status ?? ''} ${String(e.message).split('\n')[0]}`) } }
const c = github.context
out('repo', c.repo); await tryit('issue', () => c.issue); out('ctx', [c.eventName, c.ref, c.job, c.action, c.workflow, c.apiUrl, c.serverUrl, c.graphqlUrl, c.runAttempt, typeof c.runId, typeof c.runNumber, c.sha.length, c.payload.after === c.sha])
out('payload', [c.payload.repository?.full_name, c.payload.repository?.owner?.login, c.payload.repository?.default_branch, c.payload.repository?.html_url, c.payload.sender?.login !== undefined, c.payload.head_commit?.message, c.payload.ref, c.payload.pusher !== undefined, c.payload.repository?.private])
out('keys', Object.keys(c.payload).sort())
const token = core.getInput('token')
out('token', [token.length > 0, (process.env.GITHUB_TOKEN ?? 'unset').length])
await tryit('octokit', () => typeof github.getOctokit(token).rest.repos.get)
await tryit('getrepo', async () => { const o = github.getOctokit(token || 'none', {baseUrl: process.env.GITHUB_API_URL}); const r = await o.rest.repos.getContent({...c.repo, path: 'README.md', ref: 'main'}); return [r.status, r.data.name] })
await tryit('fetch', async () => { const r = await fetch(`${process.env.GITHUB_API_URL}/repos/${process.env.GITHUB_REPOSITORY}/branches/main`, {headers: token ? {authorization: `Bearer ${token}`} : {}}); return [r.status, (await r.json()).name] })
await tryit('raw', async () => { const r = await fetch(`https://raw.githubusercontent.com/${process.env.GITHUB_REPOSITORY}/${process.env.GITHUB_SHA}/marker.txt`); return [r.status, (await r.text()).trim()] })
fs.writeFileSync('m.json', JSON.stringify({problemMatcher: [{owner: 'mp', pattern: [{regexp: '^(.+):(\\d+): (warn|err) (.*)$', file: 1, line: 2, severity: 3, message: 4}]}]}))
core.info('::add-matcher::m.json')
console.log('src/a.js:3: warn from the same step')
await core.summary.addHeading('Report', 2).addTable([[{data: 'f', header: true}, {data: 'n', header: true}], ['a', '1']]).addCodeBlock('x < y', 'js').addList(['a', 'b'], true).addDetails('l', 'c').addImage('u', 'alt', {width: '1'}).addQuote('q', 'c').addLink('t', 'http://x').addBreak().addSeparator().write()
out('sum', fs.readFileSync(process.env.GITHUB_STEP_SUMMARY, 'utf8'))
