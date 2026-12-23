// what semantic-release decides, against the local bare remote
import semanticRelease from 'semantic-release';
import {Writable} from 'node:stream';
import {execFileSync} from 'node:child_process';
let log = '';
const s = new Writable({write(c, _, cb) { log += c; process.stdout.write(c); cb(); }});
const args = JSON.parse(process.argv[2] || '{}');
const r = await semanticRelease({dryRun: true, ...args}, {stdout: s, stderr: s, env: {...process.env, NPM_CONFIG_LOGLEVEL: 'error'}});
const d = (k, v) => console.log(`DIFF::${process.argv[3] || 'r'}.${k}=${JSON.stringify(v)}`);
d('next', r && [r.nextRelease.version, r.nextRelease.type, r.nextRelease.gitTag, r.lastRelease.version]);
d('commits', r && r.commits.map(c => c.subject));
d('why', (log.match(/(This run was triggered|The local branch|There are no relevant|no new version|triggered by a pull request)[^\n]*/g) || []).map(x => x.replace(/\u001b\[\d+m/g, '')));
