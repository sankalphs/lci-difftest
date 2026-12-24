const {greet} = require('./dist/index.js');
if (typeof greet !== 'function') process.exit(1);
console.log('lib ok');
