const e = process.env;
console.log('DIFF::null_using.ran=1');
console.log('DIFF::null_using.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
