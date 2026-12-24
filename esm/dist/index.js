import {readFileSync} from 'node:fs'
import d from '../data.json' with { type: 'json' }
const x = await Promise.resolve(readFileSync(new URL('../package.json', import.meta.url), 'utf8'))
console.log('DIFF::esm=' + JSON.parse(x).version + d.a + import.meta.dirname.endsWith('/esm/dist'))
