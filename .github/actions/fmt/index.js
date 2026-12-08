const e = process.env;
console.log('DIFF::fmt.ran=1');
console.log('DIFF::fmt.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
