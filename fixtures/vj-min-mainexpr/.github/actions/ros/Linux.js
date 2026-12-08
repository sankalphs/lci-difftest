const e = process.env;
console.log('DIFF::ros.ran=1');
console.log('DIFF::ros.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
