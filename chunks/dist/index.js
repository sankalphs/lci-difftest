import('./123.index.js').then(m => console.log('DIFF::chunks=' + m.v))
import('./456.index.js').catch(e => console.log('DIFF::chunkmiss=' + e.code))
