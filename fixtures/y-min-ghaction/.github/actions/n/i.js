const v = process.env.GITHUB_ACTION;
console.log(`DIFF::${process.env.INPUT_TAG}=${v === undefined ? "<unset>" : v}`);
