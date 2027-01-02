exports.sum = (...n) => n.reduce((a, b) => a + b, 0); exports.max = (...n) => n.sort().pop(); // planted bug: text sort
