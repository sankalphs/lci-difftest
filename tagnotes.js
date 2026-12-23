// Writes release notes with git; runs git without prompts, as release tools do.
import {simpleGit} from 'simple-git';
const git = simpleGit().env({...process.env, GIT_TERMINAL_PROMPT: '0'});
const log = await git.log({maxCount: 1});
console.log('DIFF::notes=' + log.latest.message);
