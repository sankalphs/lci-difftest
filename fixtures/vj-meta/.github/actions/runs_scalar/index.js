const e = process.env;
console.log('DIFF::runs_scalar.ran=1');
console.log('DIFF::runs_scalar.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
