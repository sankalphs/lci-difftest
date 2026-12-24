# ll: what the jobs of one repository leave for the jobs of another one

lci main e0abca6, checked again on 5b2d0a9. Linux (Ubuntu 24.04). "OK" = same result with and without the earlier run.
"read" = source or ADR only, not run.

| Shared place | Writer | Reader | What separates repositories | Result |
|---|---|---|---|---|
| Leg cache `<git-common-dir>/lci/cache` | a passed leg, with its outputs | same commit, later run | state folder is in the clone; key has no workspace path | **ll1**: an output with an absolute path is replayed: false green in one clone with `--isolate`, in a copied clone and in a detached worktree; false red after a rename |
| Same, worktrees on two named branches | job output with `$PWD` | other worktree | ref is in the key | OK |
| `<tool cache>/dotnet/<arch>` | setup-dotnet | every job with setup-dotnet | nothing | **ll2**: runtimes of other jobs and repositories, false green |
| Same, SDK 11 of another job | setup-dotnet 11.0.x | setup-dotnet 8.0.x, `dotnet --version` | nothing | same result as GitHub, only because the image has 11.0.101 |
| `RUSTUP_HOME/toolchains` | dtolnay/rust-toolchain | same toolchain in every repository | nothing | **ll3**: targets and components stay, false green |
| `<tool cache>/go` | setup-go with an rc | `1.25`, `1.25.x`; without host Go also `1`, `1.x`, `>=1.24` | version folder | **ll4**: the rc is taken for the range, false red |
| `<tool cache>/java/<version>` | `keytool -cacerts` in a step | every job with this JDK | version folder | comment for #1189 (files in the tool cache: ADR 0144) |
| Docker layer cache | docker action build | the same Dockerfile, any repository | nothing (image runs by id) | comment for #1022 |
| `<tool cache>/node`, global npm | `npm -g`, corepack | later legs | npm prefix per leg | known: #45 |
| `<tool cache>/python` | pip in the setup-python venv | later legs | venv in RUNNER_TEMP | OK, also `actions/cache` on `env.pythonLocation` (fixture `ll-min-pyloc`, not published) |
| Slot workspace of `--isolate` | repository A at a path | the same repository, second run, `fetch-depth: 0` | root path in the slot key | OK |
| Same | repository A at a path | repository B put at the same path, `fetch-depth: 0` | root path only | "bad object HEAD": same as #1030 |
| Action clones, per-leg copies `_legs` | remote action | all repositories | copy per leg (ADR 0093) | read |
| `actions_cache: persist` | actions/cache | later runs | in the state folder, by ref (ADR 0095) | read |
| HOME (`~/.m2`, `~/.cargo`, `~/.gitconfig`, ...) | steps | everything | nothing; some files are put back (ADR 0144) | known: #1188 to #1193, #1266, #1271 |
| `$HOME/work`, `/opt/hostedtoolcache` | `--hosted` | next hosted leg | emptied before and after each leg, lock; the tool cache is shared | read |
| RUNNER_TEMP slot | leg | next leg | emptied (ADR 0162) | read |

## Fixtures and GitHub runs

| Fixture | GitHub run | GitHub | lci e0abca6 |
|---|---|---|---|
| `ll-min-cachedpath` | 51541587832 | `prod` fails | first run fails, then green (see ll1) |
| `ll-min-dotnetside` | 51541198263 | `test` fails | green |
| `ll-min-rustside` | 51540763207 | `release`, `lint` fail | green |
| `ll-min-gorc` | 51540757686 | green | `test` fails |
| `ll-min-goranges` | 51543748966 | never the rc | rc for `1.25` and `1.25.x` |
| `ll-min-javacerts` | 51541426826 | `unit` fails | first run green, then `integration` fails |
| `ll-min-layer` | 51541594148 | new layer | old layer |
| `ll-min-dotnetsdk` | 51543741634 | SDK 11 | SDK 11 |

The repro commands are in `issues-ll.json`, `ll_c1022.md` and `ll_c1189.md`.

## Not verified

- `--hosted`: source only. actions-rust-lang/setup-rust-toolchain, `targets:` with `@stable`: source only.
- `actions_cache: persist`, `reuse: [npm-ci]` and `task_cache` between worktrees with a real difference; `dotnet workload install`; .NET previews; saved remote actions without a network; credentials of one repository seen by another.
- Whether `lci push` posts the false green of ll1: `lci push` was not run. `lci status --local` says `post   ready`.

## Filing (orchestrator)
- #1430-#1433 (ll1 #1430, ll2 #1431, ll3 #1432, ll4 #1433). Comments #1022, #1189. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones (ll2 on 5b2d0a9 not repeated: it has no setup-dotnet shim).
