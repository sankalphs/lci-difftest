const e = process.env;
console.log('DIFF::def_null.ran=1');
console.log('DIFF::def_null.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
