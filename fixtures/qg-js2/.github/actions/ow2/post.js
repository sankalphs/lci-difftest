const e = process.env;
console.log('DIFF::ow2.post=' + [e.STATE_s1, e.STATE_s2, e.STATE_s3].map(v => v === undefined ? 'u' : v).join('/'));
