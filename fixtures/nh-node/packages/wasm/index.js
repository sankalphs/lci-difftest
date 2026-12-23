const fs=require('fs'),p=require('path');const m=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(p.join(__dirname,'add.wasm'))));exports.add=m.exports.add;
