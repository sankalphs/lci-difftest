const fs = require('fs');
fs.appendFileSync('hooks.log', process.argv[2] + ',');
console.log('hook ' + process.argv[2] + ' event=' + process.env.npm_lifecycle_event);
