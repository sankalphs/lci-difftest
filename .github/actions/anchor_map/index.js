const e = process.env;
console.log('DIFF::anchor_map.ran=1');
console.log('DIFF::anchor_map.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
