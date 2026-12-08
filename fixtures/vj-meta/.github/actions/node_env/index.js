const e = process.env;
console.log('DIFF::node_env.ran=1');
console.log('DIFF::node_env.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
