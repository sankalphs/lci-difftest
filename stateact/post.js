const show = (v) => (v === undefined ? 'unset' : '[' + [...v].map((c) => c.codePointAt(0).toString(16)).join(' ') + ']');
console.log('DIFF::state_' + process.env.INPUT_MODE + '=' + show(process.env.STATE_s));
