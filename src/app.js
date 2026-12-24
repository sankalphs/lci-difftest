const {inRange} = require('./range');
const x = process.argv[2];
console.log(`${x} is ${inRange(x) ? 'in' : 'out of'} range`);
