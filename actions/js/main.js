const t = process.env.INPUT_TEXT;
console.log('DIFF::js=' + t);
if (!t.startsWith('hello')) { console.log('::error::bad ' + t); process.exitCode = 1; }
