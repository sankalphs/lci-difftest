const fs=require('fs');
fs.appendFileSync(process.env.GITHUB_OUTPUT,`o=${process.env.INPUT_X}\n`);
fs.appendFileSync(process.env.GITHUB_STATE,`k=${process.env.INPUT_X}\n`);
console.log(`DIFF::${process.env.TAG}.node-${process.env.INPUT_X}=ga:${process.env.GITHUB_ACTION} ap:${(process.env.GITHUB_ACTION_PATH||'unset').replace(process.env.GITHUB_WORKSPACE,'')} mode:${process.env.INPUT_MODE} acc:${process.env.ACC}`);
