const fs = require('fs'), path = require('path')
const phase = path.basename(__filename, '.js'), e = process.env
const n = (e.INPUT_NAME || 'none')
console.log(`DIFF::${n}.${phase}.state=${e.STATE_S || ''}|${Object.keys(e).filter(k => /^STATE_/.test(k)).sort()}`)
console.log(`DIFF::${n}.${phase}.status=${e.INPUT_STATUS}|${e.E1 || ''}|${e.LATE || ''}|${e.INPUT_REST || ''}`)
fs.appendFileSync('order.txt', `${n}.${phase} `)
console.log(`DIFF::order.${n}.${phase}=` + fs.readFileSync('order.txt', 'utf8').trim())
if (phase === 'main') { fs.appendFileSync(e.GITHUB_STATE, `S=state of ${n}\n`); console.log(`::save-state name=old::${n}`); fs.appendFileSync(e.GITHUB_OUTPUT, `out=${n}\n`) }
else { fs.appendFileSync(e.GITHUB_ENV, `LATE=${n}\n`); fs.appendFileSync(e.GITHUB_OUTPUT, `out=post-${n}\n`); fs.appendFileSync(e.GITHUB_STATE, `S=changed\n`); fs.appendFileSync(e.GITHUB_STEP_SUMMARY, `post ${n}\n`) }
if ((e.INPUT_FAIL || '').split(',').includes(phase)) { console.log(`::error::${n} fails in ${phase}`); process.exitCode = 1 }
