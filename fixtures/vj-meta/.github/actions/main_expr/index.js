const e = process.env;
console.log('DIFF::main_expr.ran=1');
console.log('DIFF::main_expr.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));
