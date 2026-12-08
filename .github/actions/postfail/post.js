const tag = process.env.INPUT_TAG;
console.log(`DIFF::${tag}.post=ran`);
process.exitCode = Number(process.env.INPUT_CODE || '3');
