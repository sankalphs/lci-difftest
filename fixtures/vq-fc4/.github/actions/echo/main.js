const tag = process.env.VQ_TAG || 'x';
console.log('DIFF::node_' + tag + '=' + JSON.stringify(process.env.INPUT_V ?? null));
