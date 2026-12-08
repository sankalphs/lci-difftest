require('fs').appendFileSync(process.env.GITHUB_STATE, 'before=1\n=x\nafter=2\n');
