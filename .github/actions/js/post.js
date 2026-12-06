const e = process.env;
const u = (v) => (v === undefined ? 'unset' : v);
console.log(`DIFF::${e.INPUT_TAG}_js_post=${u(e.STATE_st)}|${u(e.INPUT_V)}|${u(e.WRAP_ENV)}`);
