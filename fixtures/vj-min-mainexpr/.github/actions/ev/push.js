const e = process.env;
console.log('DIFF::ev.ran=1');
console.log('DIFF::ev.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
