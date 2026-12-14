const c = process.env.QA_CASE;
console.log('DIFF::' + c + '.ran=yes');
for (const k of Object.keys(process.env).filter(k => k.startsWith('INPUT_')).sort()) {
  console.log('DIFF::' + c + '.' + k + '=' + process.env[k]);
}
