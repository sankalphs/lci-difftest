// Prints the node major that runs this action (node12 compatible syntax).
var c = process.env.UL_CASE || 'nocase';
var major = process.versions.node.split('.')[0];
console.log('DIFF::' + c + '.major=' + major);
var a = process.env.ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION;
console.log('DIFF::' + c + '.allow_env=' + (a === undefined ? 'unset' : a));
