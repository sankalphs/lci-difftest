const e = process.env;
console.log('DIFF::merge.ran=1');
console.log('DIFF::merge.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
