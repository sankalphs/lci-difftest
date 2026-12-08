const e = process.env;
console.log('DIFF::out_null.ran=1');
console.log('DIFF::out_null.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
