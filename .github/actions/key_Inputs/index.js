const e = process.env;
console.log('DIFF::key_Inputs.ran=1');
console.log('DIFF::key_Inputs.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
