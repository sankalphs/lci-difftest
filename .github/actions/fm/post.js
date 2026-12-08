const mode = process.env.INPUT_MODE;
const envs = Object.keys(process.env).filter((k) => k.toUpperCase().startsWith('VQ_FM_')).map((k) => k.toUpperCase()).sort();
const paths = (process.env.PATH || '').split(require('path').delimiter).filter((p) => p.includes('vqfm-')).map((p) => p.replace(/^.*vqfm-/, ''));
console.log('DIFF::post_' + mode + '_s=' + (process.env.STATE_s ?? 'unset'));
console.log('DIFF::post_' + mode + '_c=' + (process.env.STATE_c ?? 'unset'));
console.log('DIFF::post_' + mode + '_env=' + envs.join('|'));
console.log('DIFF::post_' + mode + '_path=' + paths.join('|'));
