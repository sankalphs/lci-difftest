const fs = require('fs'), n = process.argv[2];
setTimeout(() => { fs.mkdirSync('dist', { recursive: true }); fs.writeFileSync('dist/' + n + '.js', n); fs.writeFileSync('dist/' + n + '.md', n); console.log('built ' + n); }, 700);
