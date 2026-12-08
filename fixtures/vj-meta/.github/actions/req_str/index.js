const e = process.env;
console.log('DIFF::req_str.ran=1');
console.log('DIFF::req_str.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
