const e = process.env;
console.log('DIFF::out_scalar.ran=1');
console.log('DIFF::out_scalar.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
