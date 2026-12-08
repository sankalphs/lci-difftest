'use strict';
const path = require('path');
console.log('DIFF::pa.' + process.env.GITHUB_ACTION + '.dir=' + path.basename(__dirname));
