const e = process.env;
console.log('DIFF::def_seq.ran=1');
console.log('DIFF::def_seq.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
