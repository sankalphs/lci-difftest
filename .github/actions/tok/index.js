const c = process.env.QA_CASE;
const v = process.env.INPUT_TOKEN || '';
console.log('DIFF::' + c + '.ran=yes');
console.log('DIFF::' + c + '.set=' + (v.length > 0));
console.log('tok length ' + v.length);
