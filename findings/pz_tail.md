## Comment candidate

`findings/pz_c1006.md` for #1006 (two lci processes at once).

## Fixtures

Runs are below https://github.com/sankalphs/lci-difftest/actions/runs/.

| fixture | finding | GitHub run | GitHub | lci |
|---|---|---|---|---|
| pz-min-ctrchown | pz1, pz10 | 51279229816 | green | green, but the owner of `pgdata` changes; red in a folder with a colon |
| pz-min-parchown | pz1 | 51279246632 | green | red with `--parallel 2` as uid 1000, 4 of 4 |
| pz-min-devdb | pz2 | 51279237682 | green | red, dev volume deleted, when the dev project runs |
| pz-min-compose | pz3 | 51276681647 | e2e (2) and smoke red | e2e (2) and smoke green, names (api) red |
| pz-min-imgtag | pz4 | 51279215109 | both red | cached green after the tag moved |
| pz-min-dupcmd | pz5 | 51276693896 | test (200), entry (false) red | both `success:duplicate` |
| pz-min-hup | pz6 | 51276707580 | green | containers stay after SIGHUP; next run red |
| pz-min-wtgit | pz7 | 51276701393 | green | 3 of 3 jobs red in a linked worktree |
| pz-min-scratch | pz8 | 51280193955 | green | root files; second `--isolate` run red |
| pz-min-cacheuser | pz9 | 51279619231 | green | red |
| pz-mix1, pz-mix3 | exploration | 51276990513, 51278271528 | | see below |

The harness reports MATCH for pz-min-ctrchown, -parchown, -devdb, -dupcmd, -hup, -wtgit and -scratch: it runs lci as root in a clean clone, once and with `--no-cache`. Those findings need the commands of their repro.

Branches with no folder any more (renamed or replaced fixtures): fx/pz-min-tag (51276687511), fx/pz-min-cacheown (51279222814), fx/pz-mix2 (51278146620).

## No difference

- Outputs, env, state and post steps of docker actions with CRLF, UTF-8, latin1 and heredocs; `GITHUB_PATH`; nested composites with docker actions; background docker steps with wait and cancel.
- Called workflow with container and services over a matrix; `job.container.*` and `job.services.*`; forms of `working-directory`; `GITHUB_*` and `RUNNER_*` paths; `hashFiles` in container jobs.
- Artifact modes; an image passed on with `docker save`; docker CLI from a container job (`--volumes-from`, `--network container:`, compose on the job network); docker in a custom `shell:`; 25 values of `options:`.
- An API project (lint action, redis, python matrix, gate job): green in 3 of 3 runs with `--hosted`.
- One SIGINT or SIGTERM at 0.7 to 5 s, and SIGINT during the build of an action: nothing stays.

Differences that are known or come from the test setup: #990, #991, #1002, #1006, #1028, #1039; shared workspace (ADR 0030, 0040); lci as root.

## Not verified

- Rootless Docker and `userns-remap` (pz1), submodules (pz7), a cache hit under `--hosted` after a remote tag moved (pz4): from the source only.
- pz6 with 5b2d0a9 was not run. The second effect of pz1 was not run with 5b2d0a9.
- buildx cache together with actions/cache; Docker Desktop, macOS and Windows.

## Clean-up

A permission check refused the removal of the last leftovers of the pz6 signal test, so they are still there. Both containers run, and one holds host port 16379:

- containers `lci-f965aada400f-job`, `lci-f965aada400f-r`
- networks `github_network_f965aada400f`, `github_network_3c6d4c34a7e4`
- one anonymous volume of the redis container (`3b1d933002bc...`)
- `/tmp/pz-u`, which holds the folders that the job container mounts

Also left: image `lci-action-511ec2676975`. It is probably from an exploration run of PZ (same Dockerfile content), but the folder it was built from could not be confirmed.
