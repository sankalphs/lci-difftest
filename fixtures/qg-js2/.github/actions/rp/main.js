const fs = require('fs'), p = require('path');
fs.writeFileSync(p.join(__dirname, 'post.js'), "console.log('DIFF::rp.post=new');\n");
