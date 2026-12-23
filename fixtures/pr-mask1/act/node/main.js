const esc = s => s.replace(/%/g, '%25').replace(/\r/g, '%0D').replace(/\n/g, '%0A')
const S = 'n0de%2Fsec/ret=='
console.log('@@node'); console.log('::add-mask::' + esc(S))
console.log('plain ' + S)
console.log('::group::' + esc('group ' + S)); console.log('::endgroup::')
console.log('::debug::' + esc('request header ' + S))
console.log('::error::' + esc('Request failed: token ' + S + ' is not valid'))
process.exitCode = 1
