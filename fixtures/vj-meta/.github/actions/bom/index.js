const e = process.env;
console.log('DIFF::bom.ran=1');
console.log('DIFF::bom.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
