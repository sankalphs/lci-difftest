const e = process.env;
console.log('DIFF::tag_str.ran=1');
console.log('DIFF::tag_str.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
