const v8 = require('v8');
const mb = v8.getHeapStatistics().heap_size_limit / 1048576;
console.log('DIFF::nh.limit_under_200=' + (mb < 200));
const keep = [];
for (;;) keep.push(new Array(1e6).fill(Math.random()));
