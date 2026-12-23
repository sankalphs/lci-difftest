#!/usr/bin/env node
const {sum} = require('../dist');
const xs = process.argv.slice(2).map(Number);
if (xs.some(Number.isNaN)) { console.error('not a number'); process.exit(64); }
console.log(sum(xs));
