const e = process.env;
console.log('DIFF::dup_main.ran=1');
console.log('DIFF::dup_main.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
