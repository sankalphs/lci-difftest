const e = process.env;
console.log('DIFF::empty.ran=1');
console.log('DIFF::empty.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
