const e = process.env;
console.log('DIFF::def_upper.ran=1');
console.log('DIFF::def_upper.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
