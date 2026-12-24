const isNumber = require('is-number');
var {MAX} = require('./limits');
exports.inRange = (x) => isNumber(x) && Number(x) >= 0 && Number(x) < MAX;
