import p from 'puppeteer-core'; import fs from 'node:fs';
const b = await p.launch({ executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome', args: ['--no-sandbox'] });
fs.writeFileSync('chrome.pid', String(b.process().pid)); console.log('DIFF::launched=1');
const g = await b.newPage(); await g.goto(process.argv[2]); console.log('DIFF::title=' + await g.title());
if (process.argv[3] === 'hang') await g.waitForSelector('#never', { timeout: 0 });
await g.screenshot({ path: 'shots/ok.png' }); await b.close();
