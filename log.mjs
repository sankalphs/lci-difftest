import fs from 'node:fs'
import git from 'isomorphic-git'
console.log('DIFF::commits=' + (await git.log({ fs, dir: '.' })).length)
