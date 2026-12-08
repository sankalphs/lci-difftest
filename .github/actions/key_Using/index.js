const e = process.env;
console.log('DIFF::key_Using.ran=1');
console.log('DIFF::key_Using.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
