const e = process.env;
console.log('DIFF::pst.ran=1');
console.log('DIFF::pst.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
