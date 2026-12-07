const c = process.env.XL || 'nocase';
const esc = s => s.replace(/[\u007f-\uffff]/g, ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0'));
const o = {};
for (const k of Object.keys(process.env).sort()) if (/^INPUT_/i.test(k)) o[k] = process.env[k];
console.log(`DIFF::${c}.ienv=${esc(JSON.stringify(o))}`);
console.log(`DIFF::${c}.ran_main=yes`);
