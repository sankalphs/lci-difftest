const e = process.env;
console.log('DIFF::tabs.ran=1');
console.log('DIFF::tabs.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
