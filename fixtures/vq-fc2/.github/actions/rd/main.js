const stage = process.env.STATE_rdmain ? 'post' : 'main';
if (stage === 'main') console.log('::save-state name=rdmain::1');
console.log('DIFF::rd_' + stage + '_v=' + (process.env.INPUT_V ?? 'unset'));
console.log('DIFF::rd_' + stage + '_env=' + (process.env.VQ_POSTENV ?? 'unset'));
const n = (process.env.PATH || '').split(require('path').delimiter).filter((p) => p.includes('vq-post')).join('|');
console.log('DIFF::rd_' + stage + '_path=' + n);
