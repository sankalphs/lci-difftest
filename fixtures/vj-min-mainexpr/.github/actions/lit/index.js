const e = process.env;
console.log('DIFF::lit.ran=1');
console.log('DIFF::lit.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
