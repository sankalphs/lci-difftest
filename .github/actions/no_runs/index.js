const e = process.env;
console.log('DIFF::no_runs.ran=1');
console.log('DIFF::no_runs.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
