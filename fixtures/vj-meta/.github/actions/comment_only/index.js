const e = process.env;
console.log('DIFF::comment_only.ran=1');
console.log('DIFF::comment_only.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
