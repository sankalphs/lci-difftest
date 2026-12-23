#!/usr/bin/env node
const slug = (s) => s.toLowerCase().replaceAll(" ", "-");
module.exports = slug;
if (require.main === module) console.log(slug(process.argv[2]));
