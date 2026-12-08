const e = process.env;
console.log('DIFF::req_map.ran=1');
console.log('DIFF::req_map.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
