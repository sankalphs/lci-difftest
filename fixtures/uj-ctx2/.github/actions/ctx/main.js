const path = require('path');
const { github, core } = require('../tk/tk.cjs');
const tag = core.getInput('tag');
require(path.join(process.env.GITHUB_WORKSPACE, 'scripts', 'ctx.js'))({ context: github.context, tag });
core.saveState('tag', tag);
