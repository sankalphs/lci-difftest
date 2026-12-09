const tag = process.env.INPUT_TAG;
for (const name of ['input_foo', 'ucz']) {
  const hits = Object.keys(process.env).filter((k) => k.toLowerCase() === name).sort();
  console.log(`DIFF::${tag}_${name}=${hits.map((k) => `${k}:${process.env[k]}`).join(',') || 'unset'}`);
}
// What @actions/core getInput('foo') reads.
console.log(`DIFF::${tag}_getinput=${process.env.INPUT_FOO === undefined ? 'unset' : process.env.INPUT_FOO}`);
