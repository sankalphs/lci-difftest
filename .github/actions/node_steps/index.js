const e = process.env;
console.log('DIFF::node_steps.ran=1');
console.log('DIFF::node_steps.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
