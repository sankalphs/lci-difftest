const fs = require('fs')
function read(p) {
  return fs.readFileSync(p, 'utf8')
}
console.log('reading')
read('release.json')
