const e = process.env;
console.log('DIFF::def_bool.ran=1');
console.log('DIFF::def_bool.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
