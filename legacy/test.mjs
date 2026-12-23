import data from './data.json' assert { type: 'json' };
if (data.rate !== 2) throw new Error('rate');
console.log('ok');
