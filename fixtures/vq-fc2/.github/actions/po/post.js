const fs = require('fs');
const tag = process.env.INPUT_TAG;
console.log('DIFF::post_' + tag + '_sees_postenv=' + (process.env.VQ_POSTENV ?? 'unset'));
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'p=post-' + tag + '\nk=post-' + tag + '\n');
console.log('::set-output name=pc::postcmd-' + tag);
fs.appendFileSync(process.env.GITHUB_ENV, 'VQ_POSTENV=' + tag + '\n');
fs.appendFileSync(process.env.GITHUB_PATH, '/vq-post-' + tag + '\n');
