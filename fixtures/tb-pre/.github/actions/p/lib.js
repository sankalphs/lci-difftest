module.exports = (phase) => {
  const n = process.env.INPUT_NAME || 'x';
  const mode = process.env.INPUT_MODE || '';
  console.log(`DIFF::${n}_${phase}_v=${process.env.INPUT_V}`);
  console.log(`DIFF::${n}_${phase}_env=${process.env.STEPV === undefined ? 'unset' : process.env.STEPV}`);
  if (mode === 'sleep' + phase) {
    setTimeout(() => console.log(`DIFF::${n}_${phase}_done=yes`), 80000);
  }
};
