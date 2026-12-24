import fs from 'node:fs'
console.log('DIFF::cwd=' + [process.cwd() === process.env.GITHUB_WORKSPACE, process.argv.length, process.argv[1].endsWith('/cwd/dist/index.js'), process.execArgv.length, process.stdin.isTTY === undefined, fs.fstatSync(0).isFile(), process.stdout.isTTY === undefined, process.env.FORCE_COLOR, process.version.split('.')[0]].join())
