const e = process.env; console.log('DIFF::' + e.K + '.v=' + JSON.stringify(Object.keys(e).filter(k => /^INPUT_/.test(k)).sort().map(k => k + ':' + e[k])))
console.log('DIFF::' + e.K + '.s=' + Object.keys(e).filter(k => /^STATE_/.test(k)).map(k => k + ':' + e[k]))
