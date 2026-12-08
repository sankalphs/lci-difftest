const e = process.env;
console.log('DIFF::using_num.ran=1');
console.log('DIFF::using_num.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
