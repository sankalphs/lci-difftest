const e = process.env;
console.log('DIFF::dup_in_case.ran=1');
console.log('DIFF::dup_in_case.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
