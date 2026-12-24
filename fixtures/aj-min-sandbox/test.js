import puppeteer from 'puppeteer';
const b = await puppeteer.launch({args: process.argv.slice(2)});
try {
  const p = await b.newPage();
  await p.setContent('<h1>ok</h1>');
  if (await p.$eval('h1', e => e.textContent) !== 'ok') throw new Error('wrong page');
  console.log('1 test passed');
} finally { await b.close(); }
