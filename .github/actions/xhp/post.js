const tag = process.argv[2] || 'jspost';
const p = (k, v) => console.log('DIFF::' + tag + '_' + k + '=' + (v === undefined ? 'unset' : JSON.stringify(v)));
for (const k of ['PS', 'LATE', 'P_W', 'P_WJGS', 'CG']) p(k, process.env[k]);
const sep = process.platform === 'win32' ? ';' : ':';
const path = process.env.PATH || process.env.Path || '';
p('path', path.split(sep).filter(e => e.includes('xhp')).map(e => e.split(/[\\/]/).pop()).join('|'));
