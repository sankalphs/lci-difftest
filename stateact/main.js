const fs = require('fs');
const f = process.env.GITHUB_STATE;
const mode = process.env.INPUT_MODE;
let b;
if (mode === 'bom16') b = Buffer.concat([Buffer.from([0xff, 0xfe]), Buffer.from('s=abc\r\n', 'utf16le')]);
else if (mode === 'nobom16') b = Buffer.from('s=abc\n', 'utf16le');
else b = Buffer.from([0x73, 0x3d, 0x63, 0x61, 0x66, 0xe9, 0x0a]); // s=caf\xe9
fs.appendFileSync(f, b);
console.log('main wrote state ' + mode);
