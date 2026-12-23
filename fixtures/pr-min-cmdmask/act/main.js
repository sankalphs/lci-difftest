// the same text as @actions/core: setSecret(s), startGroup, setFailed(message)
const esc = s => s.replace(/%/g, '%25').replace(/\r/g, '%0D').replace(/\n/g, '%0A')
const s = 'n0de%2Fsec/ret=='   // dummy secret
console.log('@@toolkit')
console.log('::add-mask::' + esc(s))
console.log('plain ' + s)
console.log('::group::' + esc('login with ' + s)); console.log('::endgroup::')
console.log('::error::' + esc('Request failed: token ' + s + ' is not valid'))
process.exitCode = 1
