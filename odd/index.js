const e = process.env; console.log('DIFF::' + e.K + '.v=' + JSON.stringify(Object.keys(e).filter(k => /^INPUT_/.test(k)).sort().map(k => k + ':' + e[k])))
