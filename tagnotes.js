// Writes release notes with git; gives git the env of the step with TZ=UTC.
import {simpleGit} from 'simple-git';
const git = simpleGit().env({...process.env, TZ: 'UTC'});
const log = await git.log({maxCount: 1});
console.log('DIFF::notes=' + log.latest.message);
