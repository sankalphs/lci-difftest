const e = process.env;
console.log('DIFF::node_args.ran=1');
console.log('DIFF::node_args.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
