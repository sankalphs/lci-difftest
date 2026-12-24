import puppeteer from 'puppeteer-core'
import { readFileSync } from 'node:fs'
const b = await puppeteer.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', headless: process.argv[2] !== 'headed', args: ['--no-sandbox'] })
const p = await b.newPage()
await p.setContent(readFileSync('index.html', 'utf8'))
await p.click('#add')
const n = await p.$eval('#n', (e) => e.textContent)
const dark = await p.evaluate(() => matchMedia('(prefers-color-scheme: dark)').matches)
console.log('DIFF::dark=' + dark)
await b.close()
if (n !== '1') process.exit(1)
