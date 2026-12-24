import puppeteer from 'puppeteer-core';
const b = await puppeteer.connect({browserURL: 'http://127.0.0.1:9222'});
const [p] = await b.pages();
await p.goto('data:text/html,<h1>Total: 42</h1>');
if (await p.$eval('h1', e => e.textContent) !== 'Total: 42') throw new Error('wrong total');
console.log('1 test passed');
await b.close();          // the last line of each Puppeteer example: ends the browser
