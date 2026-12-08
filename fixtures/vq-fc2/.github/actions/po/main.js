const fs = require('fs');
const tag = process.env.INPUT_TAG;
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'm=main-' + tag + '\nk=main-' + tag + '\n');
fs.appendFileSync(process.env.GITHUB_ENV, 'VQ_MAINENV_' + tag + '=main\n');
