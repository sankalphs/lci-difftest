const n = require('is-number'); console.log('DIFF::isnum=' + n(5) + ' ' + require('is-number/package.json').version); if (!n('5')) process.exit(1)
