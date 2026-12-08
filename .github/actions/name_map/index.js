const e = process.env;
console.log('DIFF::name_map.ran=1');
console.log('DIFF::name_map.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
