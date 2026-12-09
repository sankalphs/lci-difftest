const fs = require('fs');
const os = require('os');
const http = require('http');
function cls(v) {
  if (v === undefined) return 'unset';
  const b = v.split(/[\\/]/).pop();
  if (b.startsWith('ux-')) return b.slice(3).split('-')[0];
  if (b === '') return 'empty';
  return 'runner';
}
function report(p) {
  const names = (process.env.INPUT_NAMES || '').split(/\s+/).filter(Boolean);
  for (const n of names) console.log(`DIFF::${p}_${n}=${cls(process.env[n])}`);
  console.log(`DIFF::${p}_tmpdir=${cls(os.tmpdir())}`);
  console.log(`DIFF::${p}_homedir=${cls(os.homedir())}`);
  console.log(`DIFF::${p}_hdr=${http.maxHeaderSize}`);
  console.log(`DIFF::${p}_pwd=${cls(process.env.PWD)}`);
  const pk = Object.keys(process.env).filter(k => k.toLowerCase() === 'path');
  console.log(`DIFF::${p}_pathkeys=${pk.length}`);
  pk.forEach((k, i) => {
    const parts = process.env[k].split(os.platform() === 'win32' ? ';' : ':');
    console.log(`DIFF::${p}_path0_${i}=${cls(parts[0])}`);
  });
}
module.exports = { cls, report };
