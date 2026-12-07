const e = process.env;
module.exports = (phase) => console.log(`DIFF::${phase}_${e.INPUT_TAG || 'none'}=${e.INPUT_FLAG || ''}`);
