const t = process.env.INPUT_TAG;
const m = process.env.ACTIONS_CACHE_MODE;
console.log(`DIFF::${t}.mode=${m === undefined ? 'unset' : JSON.stringify(m)}`);
