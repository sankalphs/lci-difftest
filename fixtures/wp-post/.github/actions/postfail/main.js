const tag = process.env.INPUT_TAG;
console.log(`DIFF::${tag}.main=ran`);
process.exitCode = Number(process.env.INPUT_MAINCODE || '0');
