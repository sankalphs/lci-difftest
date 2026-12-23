const isOdd = require('is-odd');
exports.sum = xs => xs.reduce((a, b) => a + b, 0);
exports.odds = xs => xs.filter(x => isOdd(x));
exports.group = xs => Object.groupBy(xs, x => isOdd(x) ? 'odd' : 'even');
