const e = process.env;
console.log('DIFF::def_key_case.ran=1');
console.log('DIFF::def_key_case.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
