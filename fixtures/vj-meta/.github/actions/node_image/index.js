const e = process.env;
console.log('DIFF::node_image.ran=1');
console.log('DIFF::node_image.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
