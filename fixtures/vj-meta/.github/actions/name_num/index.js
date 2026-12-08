const e = process.env;
console.log('DIFF::name_num.ran=1');
console.log('DIFF::name_num.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
