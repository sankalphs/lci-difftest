// planted bug: the production build drops trim()
const src = "module.exports = (t) => t.trim().toLowerCase().replaceAll(' ', '-');\n";
process.stdout.write(process.argv[2] === 'production' ? src.replace('.trim()', '') : src);
