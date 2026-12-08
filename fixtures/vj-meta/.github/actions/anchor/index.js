const e = process.env;
console.log('DIFF::anchor.ran=1');
console.log('DIFF::anchor.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
