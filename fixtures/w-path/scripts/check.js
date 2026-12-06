// Planted check: the PATH must hold each directory once.
const path = require('path');
const parts = process.env.PATH.split(path.delimiter);
const n = parts.filter((p) => p.endsWith('wpz')).length;
console.log('DIFF::wpz_count=' + n);
if (n !== 1) {
  console.error('duplicate PATH entry: wpz x' + n);
  process.exit(1);
}
