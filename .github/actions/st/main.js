const fs = require('fs');
const tag = process.env.INPUT_TAG;
const f = process.env.GITHUB_STATE;
console.log('::save-state name=k::cmd-' + tag);
console.log('::save-state name=onlycmd::c-' + tag);
let text = 'k=file-' + tag + '\n';
text += 'hd<<ghadelimiter_7d1c2f\nline1\nline2\nghadelimiter_7d1c2f\n';
text += 'Mixed=m-' + tag + '\n';
text += 'mixed=lower-' + tag + '\n';
if (tag === 'b') {
  text += 'big=' + 'x'.repeat(200000) + '\n';
}
fs.appendFileSync(f, text);
// Leave a value that must not leak into the next step's post.
if (tag === 'a') fs.appendFileSync(f, 'onlya=1\n');
