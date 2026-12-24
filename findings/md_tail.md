## Table: commit, assumption, test, result

"right" means that main gives the result of GitHub. The run URLs of the fixtures are below the table.

| Commit | What it assumes | Test next to it | Result |
|---|---|---|---|
| 450c6b25 (#801), 98f57159: v6 credentials file | the repository is at the host path or at `/github/workspace` | job container, path with a space, link, `.git` moved, worktree, `GIT_DIR`, `TMPDIR` that is a link, docker `-v .../github/workspace` | **md2** in a job container; the rest right (local only, except the container) |
| bfa6d48d (#784): gone branches | `origin/HEAD` is there | clone without it, remote that does not answer, remote that refuses | **md3**; right when the remote refuses at once |
| cad8db57 (#756): stdlib tests of the cached Python | the network answers | tool cache is filled and the network is silent; 3.14t, 3.15 beta, 3.9 | **md4**; the URLs asked for are the right ones |
| e3599fd7, ADR 0108, 0169: run number in the leg key | the listed texts are all texts | `container:` env, `services:` env, call input, matrix, composite, script | **md5** for `container:` and `services:`; composite and script files are documented limits |
| 0b789329 (#703): one workspace path for artifact jobs | the container is started after the checkout moved the slot | two jobs with an artifact and `container:`, also a host job and then a container job; build of the parent commit and of the commit | wrong, but already in #1028 (comment pw1). With 5b2d0a9 and with 0b789329~1 the first run is right |
| 0b789329: the clone of the last job is used again | a slot has no state of another job | `md-slot`: 8 jobs with `fetch-depth`, `sparse-checkout`, `path:`, hooks, tags, stash, notes, worktree, `info/exclude`, `info/attributes`, assume-unchanged, extra remotes, ignored files, a file beside the workspace and in RUNNER_TEMP | right |
| 0b789329: legs wait for the path | the wait is short | two `lci run --isolate` at once | right, but the second waits for each artifact job of the first (14.7 s and 7.6 s) and prints nothing about it |
| 6f80df65, f7756a03, b93a9cbf: refused filter patterns | the new refusals are those of GitHub | `md-pats`: 56 patterns in `branches`, `paths` and `tags`, 89 files | right except `\é` (GitHub refuses, lci takes it): known, comment of pa |
| 8feb3bd3 (#757): permissions of a called workflow | the workflow level is checked too | `md-accept`: 7 callers and 10 called workflows, 67 pairs | right except two pairs with no `permissions:` in the caller (`read-all`, `models: read`): this depends on the default of the repository, which lci does not know |
| 50734ab1, 4d6785a3, 37014250, 1078238b, 1439d03e, 11a57e12, 45e5a186, c3111804, 59a7c6ec, 021e0871, 717c60b2, a4a262f9, aa409d41, 72839e05 | names, ids, strategy, environment, timeout | `md-accept` (`misc.yml`, `names.yml`): `_x` ids, `__in` in a composite, spaced `if:`, blank job name, object in a matrix name, empty environment, `0x5` as max-parallel, null/true/"true" in a matrix, `include` in another case, spaced `uses:` | right. A called workflow whose matrix or name reads a matrix value of the caller is a documented gap |
| 1c2a56c7, a284203c, 81d035fc, 79da4063: hashFiles walk | a directory is skipped only when no pattern can match | `md-globs`: 93 patterns with links, dot names, negation, ranges, braces, trailing slash | right except `a\{1\}/f` (escaped braces: GitHub matches, lci gives ''), low, near pm-min-globrest |
| 69c9b6c5: upload-artifact skips entries | same | 36 patterns | right except `[]z]/f` (see pm-min-globrest) and `?`/`??` with a character outside the BMP (GitHub counts 2) |
| b96bc096, d16f6ccb, fbebb856, 5b9724d4, 5f35c0a1: composite and `continue-on-error` | - | `md-mix2` | right; only the key order of `toJSON(steps)` differs (ADR 0117) |
| add1f7ab, 3655f245, 0951ee5a, b9bd765c, dabc8349, 803549a1, 3417f4c7: start of a step | - | `md-mix2`: PWD through a link, SIGPIPE/SIGINT masks, stdin, umask, oom, process group, left processes; clone that is reached through a link; 500 other processes on the host | right. Each step costs about 10 ms more (a helper process of lci): 400 steps 1.4 s, now 5.2 s |
| 377baf10 (#762, #787, #676): the user's git config is put back | the file is a plain file | `~/.gitconfig` as a link, a relative link, a link to a read-only file, only `~/.config/git/config`, none, a dangling link | right (local only) |
| 490dd358, b63521f0: `--failed` | - | failed matrix leg with artifacts, shared and `--isolate` | right as documented (`--failed` keeps attempt 1, ADR 0108) |
| 88857dfb (#735), ADR 0193: stamps | - | read; 120,000 ignored files | right; the first run takes twice as long (6.8 s, now 13.9 s), the second is faster (5.6 s, now 1.1 s) |
| b25691a5: .NET mask patterns | - | read; 1500 masks and 200,000 lines | output not compared; 5.8 s and 20 MB, now 25 to 29 s and 194 MB |
| 2694dbef, 7cadf28e, 3a1fcf72: matchers | - | `md-min-loglines`: 300,000 lines after setup-node and setup-python | 0.3 s, now 4.9 s, as 5b2d0a9 did not run these matchers. GitHub needs 7 s with and without them, so this is not reported |
| 6dacacbd (#812), ace88a9b (#726), e1e34c1e (#701), c9144d4e (#772) | - | read | already covered by pe, pc, pb/pn/pq and pd. Rust shim with a silent network: goes on after 30 s |
| 64c683b7, 535f944d, 81005ec8, 9d0eba7a, 52b73b8f, 79232a89, 92333ad9, 4c455a8f, c88761c3, 6abcb1a3, 29440acd, cbc6a854, 7010f62f, cd3b2c92, 576926a8, febfdeea, 8b91813e, 7932bada, 5eb96331, 82fd4a25, 764a60fc, 1b275304, 4dfadc90, ed1cdf3b | - | read | no suspicion left; no own fixture for most of them |

Speed of the rest (old build, then main): 200 legs 0.8 s, 5.6 s; 250 workflows 4.0 s, 15.5 s; very long expressions more than 55 s, 1.2 s (better); `hashFiles('**')` failed, 4.4 s.
About 0.7 s of each main time is the `git ls-remote` of md3 (the test clones have no `origin/HEAD`).

## Fixtures

| Fixture | GitHub | Result |
|---|---|---|
| md-min-needsall | 51462492259 | md1 |
| md-min-boxcred | 51463496624 | md2 |
| md-min-newbranch | 51465381971 | md3 (the workflow itself is trivial) |
| md-min-pyoffline | 51467149314 | md4 |
| md-min-boxrunnum | 51465388204 | md5 |
| md-min-boxart | 51464234784 | known, #1028 |
| md-min-loglines | 51464472462 | speed only |
| md-globs | 51463196700 | two low differences, see the table; two legs failed on GitHub as the artifact was not there yet right after the upload |
| md-mix2 | 51463490516 | match, except `Actions/Upload-Artifact@V4` (ref in another case; the shims do not read the ref, ADR 0039) |
| md-box | 51464242833 | container job with composite and JS actions: match (umask of `docker exec` is 0000 with the docker of this host, also without lci). The v6 leg fails in lci only as `ln -s real link` runs twice in the shared workspace |
| md-box2 | 51465163755 | container job with setup actions, cache, step timeout, services: known pt1 (`~` of actions/cache), pu20 (empty env value); the rest matches |
| md-slot | 51464349506 | match |
| md-pats | 51464613723 and the other runs of the branch | match except `\é` |
| md-accept | 51465570133 (`names.yml`) and the other runs of the branch | match except the two pairs in the table |

GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/ and the number.

## Not verified

- md2: only the header in the git config was read; no push or fetch with a real token.
- md4: the commit is from reading, not from a build. A server that accepts TLS and then stalls was not tested (the code allows 30 minutes).
- md5: two runs of one commit on GitHub were not compared; the GitHub run shows only that the container gets the number of its run.
- The lci runs were done as root; nothing about a normal user. Linux only.
- `md-accept`, `names.yml`: job `t` was compared in a local copy without the calls that lci does not support.
- `lci push`, `lci post` and `--hosted` were not run (`run --hosted` only for the time of md3).
