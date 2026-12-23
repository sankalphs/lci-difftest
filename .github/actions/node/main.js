console.log('A|node main before');
console.log('##[add-matcher]' + require('path').join(process.cwd(), '.github/m/a.json'));
console.log('A|node main after');
console.error('A|node stderr');
