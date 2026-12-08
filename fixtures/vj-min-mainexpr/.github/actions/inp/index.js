const e = process.env;
console.log('DIFF::inp.ran=1');
console.log('DIFF::inp.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
