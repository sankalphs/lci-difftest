const e = process.env;
console.log('DIFF::req_maybe.ran=1');
console.log('DIFF::req_maybe.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
