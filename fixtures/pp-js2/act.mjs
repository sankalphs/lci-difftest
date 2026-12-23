import * as core from '@actions/core'
import * as github from '@actions/github'
const c = github.context
core.startGroup('ctx'); console.log(JSON.stringify({ ev: c.eventName, ref: c.ref, wf: c.workflow, act: c.action, job: c.job, repo: c.repo, issue: c.issue.number ?? null, sha: c.sha === process.env.GITHUB_SHA, api: c.apiUrl, att: c.runAttempt, num: typeof c.runNumber, id: typeof c.runId })); core.endGroup()
console.log('payload', JSON.stringify({ ref: c.payload.ref, before: c.payload.before, base: c.payload.base_ref, created: c.payload.created, forced: c.payload.forced, commits: c.payload.commits?.length, head: c.payload.head_commit?.message, added: c.payload.head_commit?.added?.length ?? null, repo: c.payload.repository?.full_name, def: c.payload.repository?.default_branch }))
core.error('err 1, 50%\nl2', { title: 'T: a,b', file: 'src/a.js', startLine: 2, endLine: 3 })
core.warning(new Error('w')); core.notice('n', { file: 'src/a.js', startLine: 1, startColumn: 2, endColumn: 4 })
core.setOutput('o', { a: 1 }); core.exportVariable('EV', 'x\ny'); core.addPath('/opt/pp-x'); core.setSecret('s3cr3t-pp'); console.log('s3cr3t-pp')
await core.summary.addHeading('H').addTable([[{ data: 'a', header: true }], ['b']]).addLink('l', 'https://example.com').addCodeBlock('x', 'js').write()
await core.summary.addRaw('second').addEOL().write()
console.log(core.platform.platform, core.platform.arch, core.isDebug(), (await core.platform.getDetails()).isLinux)
console.log(JSON.stringify(core.getInput('nope')), core.toPlatformPath('a/b'))
core.setFailed('failed here')
