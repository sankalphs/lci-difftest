import {spawnSync} from 'node:child_process'
const r = spawnSync('node', ['-p', 'process.version.length > 0'], {encoding: 'utf8'}); console.log('DIFF::child=' + r.stdout.trim() + spawnSync('sh', ['-c', 'echo ::set-output name=x::viachild; echo x=file >> $GITHUB_OUTPUT'], {stdio: 'inherit'}).status)
