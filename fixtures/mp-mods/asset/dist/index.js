import {readFileSync} from 'node:fs'
import {Worker} from 'node:worker_threads'
const w = new Worker(new URL('./w.js', import.meta.url)); w.on('message', m => { console.log('DIFF::asset=' + m + readFileSync(new URL('./t.txt', import.meta.url), 'utf8').trim()) })
