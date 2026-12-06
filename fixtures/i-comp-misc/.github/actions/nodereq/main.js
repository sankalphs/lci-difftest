const e = process.env;
const u = (v) => (v === undefined ? 'unset' : JSON.stringify(v));
console.log(`DIFF::nodereq_need=${u(e.INPUT_NEED)}`);
console.log(`DIFF::nodereq_opt=${u(e.INPUT_OPT)}`);
console.log(`DIFF::nodereq_extra=${u(e.INPUT_EXTRA)}`);
