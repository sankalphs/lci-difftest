const s = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  process.stderr.write('  File "n.py", line 1, in f\n'); await s(300); process.stdout.write('progress\n'); await s(300)
  process.stderr.write('  at x\n'); await s(300); process.stdout.write('OtherError: out\n'); await s(300); process.stderr.write('NodeError: err\n'); await s(300)
  process.stderr.write('::warning::on stderr\n')
})()
