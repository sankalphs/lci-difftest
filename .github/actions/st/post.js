const tag = process.env.INPUT_TAG;
const keys = Object.keys(process.env).filter((k) => k.toUpperCase().startsWith('STATE_')).map((k) => k).sort();
console.log('DIFF::post_' + tag + '_keys=' + keys.join('|'));
console.log('DIFF::post_' + tag + '_k=' + (process.env.STATE_k ?? 'unset'));
console.log('DIFF::post_' + tag + '_onlycmd=' + (process.env.STATE_onlycmd ?? 'unset'));
console.log('DIFF::post_' + tag + '_hd=' + JSON.stringify(process.env.STATE_hd ?? null));
console.log('DIFF::post_' + tag + '_mixed=' + (process.env.STATE_Mixed ?? 'unset') + '/' + (process.env.STATE_mixed ?? 'unset'));
console.log('DIFF::post_' + tag + '_onlya=' + (process.env.STATE_onlya ?? 'unset'));
console.log('DIFF::post_' + tag + '_biglen=' + (process.env.STATE_big ?? '').length);
