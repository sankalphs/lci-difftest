console.log('@@fail'); process.exitCode = 1
process.stdout.write('::error::' + 'Error: Command failed\n  at x (y.js:1)\n\nstderr: bad 5%'.replace(/%/g, '%25').replace(/\n/g, '%0A') + '\n')
