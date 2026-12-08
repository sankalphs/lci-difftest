const e = process.env;
console.log('DIFF::utf16.ran=1');
console.log('DIFF::utf16.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
