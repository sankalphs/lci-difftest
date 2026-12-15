const m = process.env.QG_MODE;
console.log('DIFF::ex.' + m + '.start=1');
if (m === 'str3') process.exit('3');
if (m === 'frac') { try { process.exitCode = 2.5; console.log('DIFF::ex.frac.set=ok'); } catch (e) { console.log('DIFF::ex.frac.set=' + e.code); } }
if (m === 'str0') process.exit('0');
if (m === 'neg') process.exit(-2);
if (m === 'big') process.exit(4294967296);
if (m === 'beforeexit') { let n = 0; process.on('beforeExit', () => { if (n++ < 2) setTimeout(() => console.log('DIFF::ex.beforeexit.tick=' + n), 10); else process.exitCode = 6; }); }
if (m === 'exitcb') { process.on('exit', (c) => { console.log('DIFF::ex.exitcb.code=' + c); process.exitCode = 0; }); throw new Error('qg-throw'); }
