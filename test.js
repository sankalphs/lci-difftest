console.log(`DIFF::node${process.version.split('.')[0]}=${process.env.DATABASE_URL}`)
if (process.env.DATABASE_URL !== 'sqlite:ci.db') { console.log('works on the wrong database'); process.exitCode = 1 }
require('node:fs').globSync('*.js')   // new in Node 22: the planted bug of the leg with Node 20
