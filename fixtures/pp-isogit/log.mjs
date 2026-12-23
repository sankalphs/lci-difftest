import fs from 'node:fs'
import git from 'isomorphic-git'
import { simpleGit } from 'simple-git'
const dir = process.cwd()
try { console.log('DIFF::simple=' + (await simpleGit(dir).log()).total) } catch (e) { console.log('DIFF::simple=' + e.message.split('\n')[0]) }
console.log('DIFF::branch=' + await git.currentBranch({ fs, dir }))
console.log('DIFF::iso=' + (await git.log({ fs, dir })).map(c => c.commit.message.trim()).join('|'))
