const e = process.env;
console.log('DIFF::in_unk.ran=1');
console.log('DIFF::in_unk.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
