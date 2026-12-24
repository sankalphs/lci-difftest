import fs from 'node:fs'
fs.rmSync(new URL('..', import.meta.url), {recursive: true})
console.log('DIFF::gone=' + 'ran')
