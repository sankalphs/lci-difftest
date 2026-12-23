// Release notes from git: compare link from the push URL, commits since the last tag.
import {simpleGit} from 'simple-git';
const git = simpleGit();
const remotes = await git.getRemotes(true);
const push = remotes[0].refs.push;
console.log('DIFF::notes.push=' + push);
const m = push.match(/^https:\/\/github\.com\/([^/]+\/[^/]+?)(\.git)?$/);
console.log('DIFF::notes.link=' + (m ? `https://github.com/${m[1]}/compare` : 'no match'));
const log = await git.log({maxCount: 1});
console.log('DIFF::notes.commits=' + log.all.length);
if (process.argv[2] === '--check' && !process.env.NOTES) process.exit(4); // planted bug
