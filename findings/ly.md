# LY: lci state across versions and configurations

Linux only. Builds: **old** 5b2d0a9 (2026-12-07), **main** e0abca6, **b13** 8d724e65 (batch 13; the pull request was merged on 2026-12-24 as 2e412f57, its last commit changes one test only). Some checks also with **138b83f2** (2026-12-14).

## 1. Map of the state files

| State | Place | Format and key | Read by | Other or unknown version |
|---|---|---|---|---|
| Runs | `<git common dir>/lci/runs/<time>-<id>/` (`result.json`, step logs, `artifacts/`) | **no version**. Artifacts: old `artifacts/<name>`, main and b13 `artifacts/<workflow file>/<name>`. `job_needs`, `leg_outputs` and the inputs are new fields | `logs`, `trace`, `--failed`, `--rerun`, `--workflow-run` | missing fields read as empty: comment on #1121 |
| Last records | `last/<sha>[.<root>][.full].json`, `last.lock` | no lci version | `status`, `post`, `push` | read as it is (#1118); `accept_skips` is checked again by the reader with its own rules |
| Leg cache, task cache | `cache/<sha256>.json` | key has the binary (release: version and commit; dev build: sum of the file), tree, commit, configuration, secrets MAC | `run` | another build always misses |
| Salt, counters | `salt`; `run-numbers/`, `run-attempts/` | none | `run` | same in all builds |
| Concurrency groups | `concurrency/<group>/` (`.lock-run`, `.lock-meta`, `holder`, `pending`, `cancel`) | none | `run` | shared by all builds: old, main and b13 wait for and cancel each other |
| `actions/cache` with `persist` | `actions-cache/index.json`, `entries/*.tgz` | `format: 1` **in all builds**, though the content changed (hard links, folder-only lines, `roots`) | cache shims | taken as its own: **ly1** |
| npm snapshots, npm marker | `npm-snapshots/<key>/`, `node_modules/.lci-npm-ci` | `format: 2`; key of the inputs. The key of old differs from main, that of main and b13 is the same | `reuse:` | other format or key: not used |
| Slots | `<tmp>/lci-slots/<hash>/`, marker in `.git/lci-slot` | old `v1`, main and b13 `v2` | `--isolate` | other marker: new clone |
| Temp slots | `<tmp>/lci-temp-<n>`, `.lock` | none | `run` | emptied when taken; b13 makes private folders |
| `--hosted` layout | `~/work`, marker `.lci-hosted`, lock in `<tmp>` | marker file | `--hosted` | shared by all builds |
| Tool cache | `<user cache>/lci/toolcache` or `LCI_TOOL_CACHE`; `.lci-complete`, `<arch>.complete` | the marker holds the URL, not the lci version | setup shims | taken as complete, also when a job changed it: **ly2** |
| Action store | `<user cache>/lci/actions/<owner>/<repo>/<sha>`, `refs/` | old: files in `<sha>/`; since #148: `<sha>/files/` | `remote_actions` | "damaged": removed and downloaded again: **ly3** |
| Home journal (b13) | `<user cache>/lci/home/` | JSON | b13 `run` | main and old ignore it; the next b13 run still puts the files back |
| Hook | hooks folder, `pre-push`, `pre-push.lci-chained` | marker `v1` in all builds, script changed in b13; absolute path of the binary | git | stays until `lci hook install`: comment on #1073 |
| Docker action images | `lci-action-<hash of path>:latest` | | `run` | built in each run, used by image ID: no effect |
| `.lci.yml` | repository | main adds the kinds `vars` and `token` to `accept_skips` | all | unknown key or kind: exit 2 with a clear text (`config.unknown_key`, `config.invalid`) |

## 2. Pairs

`ly_pairs.py`, fixture `ly-mix` (matrix with artifacts and outputs, `actions/cache`, `npm ci` with all `reuse` keys, local JavaScript, composite and Docker actions, full history). One clone, home, temp folder and tool cache for both builds; ten runs for each pair in the order A B A B B A B B A A over four commits (good, bug, other bug, fix); each run is compared with the same build in a new clone. After three of the runs also `status`, `logs`, `trace`, `cache info` and `doctor`.

| A, B | default | `--isolate` | `--hosted` | `--isolate`, `persist` |
|---|---|---|---|---|
| old, main | ok | ok | ok | ok here; ly1 with a line such as `pkgs/*/` |
| old, b13 | ok | ok | ok | as above |
| main, old | ok | ok | ok | **old loses the hard link** (ly1) |
| main, b13 | ok | ok | ok | ok |
| b13, old | ok | ok | ok | **old loses the hard link** (ly1) |
| b13, main | ok | ok | ok | ok |

240 runs, 10 differences, all of them the hard link. The bug commits were red in each pair (no stale pass).

Other checks over all pairs (and A = B):

| Check | Result |
|---|---|
| `--failed` after a red run of A, with artifacts, outputs and jobs below | old, then main or b13: wrong (comment on #1121); the rest ok |
| `--rerun <id>`, `--rerun last`, `--workflow-run <id>` on runs of A | ok, but inputs of a dispatch run of old are lost without a word |
| Slot with left-overs of the steps (`ly_slot.py`: branch, stash, hooks, flags, nested repository, FIFO, lock files, split index, modes) | ok; only old after old fails (known, fixed) |
| B while A runs in the same clone (`--isolate`, with and without `persist`) | ok: run ids, slots, artifacts and cache entries stay apart |
| B while A runs, `concurrency:` of a job (wait) and of a workflow (`cancel-in-progress`), fixture `ly-conc` | ok: B waits for A, or A is cancelled |
| B while A runs, `remote_actions` | old with main or b13: ly3; the rest ok |
| A killed in a step, then B, then b13 | ok; the change in the global git config stays unless A is b13 (#1076) |
| `reuse: [npm-ci, npm-ci-snapshot]` | no install of old is used by main; main and b13 share (a patch step stays in effect, known) |
| Hook of old or main, then b13 | comment on #1073 |
| `status` of B on a run of A | verdict from the stored gaps with the rules of B; gaps that A did not know are missing (#1118) |

## 3. Configuration changes with one build

`ly_conf.py`, main and b13, leg cache on, second run compared with `--no-cache`.

- **Run again (ok):** `env`, `vars`, secret value (also of the same length), `isolate`, `hosted`, `toolchains`, `shells.bash`, `os_policy`, `remote_actions`, `LCI_DOCKER=0`, `core.autocrlf` (also with a split index), skip-worktree with another content, amended commit, other remote, other branch, a changed ignored file that a needed job wrote.
- **Cached and right:** nothing changed, `parallel`, `git gc`, `skip_jobs` on and off (the needing job runs again).
- **Cached though the result differs, by design (ADR 0037) or known:** another content of the bash that `shells.bash` names (host tool), global git config (host), repository folder renamed (path in the output), `git sparse-checkout` of the user (known).
- `accept_skips` removed after the run: `status` gives `guard.incomplete` at once.

## 4. Not verified

- An action tag that moves (only `actions/*` allowed, no own tag), the clock set back (no `faketime`), stdlib tests of a Python that an older lci installed (python.org is refused here).
- ly2 with a real `npm install -g` or `corepack enable` (not allowed on this machine): a `run` step writes the file.
- Windows, macOS, WSL.

## 5. Files

- Issues: `issues-ly.json` (ly1 to ly3). Comments: `ly_c1121.md`, `ly_c1073.md`.
- Published fixtures: `ly-min-persist`, `ly-min-npmg`, `ly-min-store`, `ly-min-failed`, `ly-min-below`. Local only: `ly-mix`, `ly-slot`, `ly-conf`, `ly-cfg`, `ly-kill`, `ly-par`, `ly-wfrun`, `ly-npm`, `ly-roots`, `ly-conc`.
- Drivers: `ly_drv.py` (library), `ly_pairs.py`, `ly_slot.py`, `ly_conf.py`, `ly_both.py`, `ly_kill.py`, `ly_npm.py`, `ly_try.py`. They need `LY_BINS` and `LY_WORK`.
- `python3 harness/linux_host.py compare ly-min-persist` shows a difference in job `use`: the harness runs in the shared work tree, where `pkgs/` of the first job is still there. The test needs `--isolate`.

## Filing (orchestrator)
- #1485-#1488 (ly1 #1485, ly2 #1486, ly3 #1487, ly4 #1488). Comments #1073, #1121; after the merge of batch 13 also #862, #886, #927, #947, #948, #1074. All blocks repeated on e0abca6, batch 13 and the merged main 0816af9d. ly4 is the fault of findings/lp_c862.md.
