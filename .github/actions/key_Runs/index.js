const e = process.env;
console.log('DIFF::key_Runs.ran=1');
console.log('DIFF::key_Runs.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
