# NK: retest of the issues closed 2026-12-15 to 2026-12-22 on lci main e0abca6 (Linux)

Host: Ubuntu 24.04, lci main e0abca6; neighbours also on 138b83f2 and 5b2d0a9. 193 issues, all closed as `completed`, none with a closing comment (the commit closed them). Each fixture ran with its own HOME and TMPDIR and was compared with the published GitHub run; issues with special conditions were tested with the repro of the body.

| result | number | issues |
|---|---|---|
| partly fixed | 7 | 653, 699, 743, 747, 788, 835, 839 |
| fixed | 151 | all others in the table |
| fixed, neighbour differs | 11 | 655, 680, 689, 714, 716, 752, 768, 796, 822, 838, 847 |
| already retested | 4 | 659, 724, 741, 812 |
| left out | 19 | 669, 670, 673, 690, 721, 729, 731, 732, 749, 778, 782, 808, 814, 815, 816, 817, 829, 852, 856 |
| not verifiable | 1 | 756 |

No issue still happens in full. Nothing here says anything about Windows or WSL.

## New findings (`issues-nk.json`)

| key | fixture | GitHub run | title |
|---|---|---|---|
| nk1 | nk-min-skipcall | https://github.com/sankalphs/lci-difftest/actions/runs/51408670214 | A reusable workflow call whose jobs are all skipped has no outputs in lci: `needs.<call>.outputs.x` is empty and a job that tests it is skipped; GitHub still evaluates the outputs |
| nk2 | nk-min-dispatchtype | https://github.com/sankalphs/lci-difftest/actions/runs/51408627720 | `workflow_dispatch` input with an unknown `type:` (`bool`, `Boolean`, `int`) or a scalar `options:` makes lci refuse the workflow; GitHub runs it on push (false red) |
| nk3 | nk-min-legconc | https://github.com/sankalphs/lci-difftest/actions/runs/51408690138 | Job `concurrency:` that fails for one matrix leg: GitHub fails the job and starts no leg; lci runs all legs green with a gap (false green) |
| nk4 | nk-min-legshell | https://github.com/sankalphs/lci-difftest/actions/runs/51408702127 | `defaults.run.shell` that fails for one matrix leg stops the whole `lci run` (exit 2); GitHub fails only that leg and runs the other legs, jobs and workflows |
| nk5 | nk-min-compenv | https://github.com/sankalphs/lci-difftest/actions/runs/51408681730 | (main only) (low) Composite step with a failing `env:` that `uses:` another composite action: lci runs the default steps of the inner action; GitHub runs only its `always()` steps |
| nk6 | nk-min-trailcomma | https://github.com/sankalphs/lci-difftest/actions/runs/51411238983 | (low) A comma after the last argument of a function (`format('{0}', x,)`) in a job `name:`, `if:` or `strategy:`: GitHub accepts it, lci fails or skips the job (false red) |
| nk7 | nk-min-tagnum | https://github.com/sankalphs/lci-difftest/actions/runs/51408637480 | (low) `!!float .inf`, `!!float .nan`, `!!int 2.0` and `!!int 1e2` make lci refuse the workflow file; GitHub reads them as numbers (false red) |
| nk8 | nk-min-compshell | https://github.com/sankalphs/lci-difftest/actions/runs/51408723503 | (low) Composite step whose `shell:` expression fails: GitHub still runs the later `if: always()` steps of the action; lci ends the action at once |
| nk9 | nk-min-memstr | https://github.com/sankalphs/lci-difftest/actions/runs/51408713703 | (low) `startsWith()`, `endsWith()` and `contains()` of two strings that are together over the memory limit pass in lci; GitHub fails the step (false green) |

## Comment candidates

`nk_c<issue>.md`: 653, 788, 699, 839 (the most useful), 443, 835, 743, 747, 689, 680, 594 (closed issues), 1048 and 1112 (open issues, one more form each).

## Neighbours that match GitHub

- actions/cache: 31 forms of key, restore-keys and path (`nk-xcache`, https://github.com/sankalphs/lci-difftest/actions/runs/51410103374).
- actions/checkout with `--isolate`: v4, v5 and v6, with and without credentials, second checkout, `ref`, `fetch-depth`, `filter`, sparse checkout, modes of files, 12 other global git keys (`nk-xco`, https://github.com/sankalphs/lci-difftest/actions/runs/51410095188).
- setup-java v5 and v6 Maven and Boolean inputs, psf/black inputs (`nk-xshim`, https://github.com/sankalphs/lci-difftest/actions/runs/51410678987 and https://github.com/sankalphs/lci-difftest/actions/runs/51410679104). A wrong `java-package` or `architecture` passes in lci with the documented note.
- upload-artifact inputs, shells, working directories, `hashFiles` patterns, composite outputs, number literals, cache-mode, queue, permissions of calls, job ids of 100 characters, aliases, `env:` as an expression, step and job timeouts in composite and node actions (`nk-xfile`, `nk-xrun*`, `nk-xsh`, `nk-xtime`).

## Notes, not filed

- `timeout-minutes: 1e400` is accepted by GitHub and refused by lci; an input `type: ſtring` is accepted by GitHub. Both are exotic.
- Job `if:` with `github.triggering_actor`, `actor_id`, `repository_owner_id` or `repository_visibility`: empty in lci without a token (ADR 0085).
- A checkout that fails because the `ref:` does not exist leaves a repository with an unborn `master` on GitHub and an empty folder in lci (visible only after `continue-on-error`; `nk-xco` job `r_short`).
- setup-uv and setup-bun with a version that does not exist pass with the uv or bun of the host and a `version-mismatch` gap (documented rule of the shims).
- A setup-uv step with `==0.9.5` passes on GitHub when an earlier step of the job put that version in the tool cache; so the rows `==`, `===` and `=` of `nk-xshim` say nothing about #843.

## Table

Columns: "comment" is the date of comments after the close; "earlier" lists other findings files on e0abca6 that name the issue.

| # | title | fixture | platform | fix | comment | earlier | result on e0abca6 |
|---|---|---|---|---|---|---|---|
| 653 | Filter patterns with regex escapes that GitHub refuses (`\1`, `\q`, `\u0032`, `\p{L}`) run the workflow in lci | se-ev1, se-ev2, pa-min-cls | Linux | b93a9cbf | - | - | **partly fixed, fix also too wide** (`nk_c653.md`): 22 escape forms still run; octal escapes `\10` … `\400` are refused but valid |
| 654 | `concurrency.cancel-in-progress` that evaluates to `''` or null runs green in lci (read as false); GitHub fail | se-min-cipempty | Linux | e31fcbfb | - | - | fixed; lci shows the refused job as failed, GitHub creates no job |
| 655 | (main only) An explicit `!!int 1_0` or `!!float 1_0.5` tag is refused at load; GitHub reads 10 and 10.5 and ru | sc-min-tagint | Linux | 45fdbdfc | - | - | fixed for `_` forms; other explicit tags left (nk7) |
| 656 | A reusable-workflow input type written with capitals (`type: Number`, `type: STRING`) refuses the callee at lo | sc-min-calltype, sc-min-callin | Linux | 34a622ba | - | - | fixed; fixture matches GitHub |
| 657 | (low) setup-go/setup-python version files: go.mod with CR-only or U+2028 line ends has no go line in lci; uppe | sf-min-gomodle, sf-min-vfcase | Linux | 5eb96331 | - | - | fixed; rows that differ are the tool versions of the host (gap `version-mismatch`) |
| 658 | setup-python: Pipfile detection is a path substring on GitHub; lci compares the base name | sf-min-pipfile | Linux | 82fd4a25 adba9448 | - | - | fixed; differences are host tool versions |
| 659 | (low) setup-python version lines: an indented `#` line in .python-version and a blank middle line in the `pyth | sf-min-pyplain | Linux | 764a60fc 7f00e8ef | 2026-12-23 | pg | already retested: our comment after the close (outputs of the version before the blank line missing) |
| 660 | (low) setup-go v7: a step that fails on an invalid `cache:`/`check-latest:` boolean still exports GOTOOLCHAIN= | sf-min-gotcexp | Linux | ed1cdf3b 3e2c7f09 | - | - | fixed; differences are host tool versions |
| 661 | (low) upload-artifact: `compression-level: '0xA'` passes in lci; GitHub fails (JavaScript parseInt reads hex) | sf-min-arthex | Linux | c7ba2f03 722fb01b | - | - | fixed; fixture matches GitHub |
| 662 | (low) checkout: `ref:` of NBSP + a commit SHA checks out the commit in lci; checkout v4.4.0+/v6/v7 fetch it as | sf-co-min-shared, sf-co-min-iso | Linux | 73e07bde | - | - | fixed; job `filterbad` differs by design (#147) |
| 663 | (low) setup-java version files: a number in a `#` comment line of .java-version is selected on GitHub; `JAVA`  | sf-min-java | Linux | 0b4b0317 | - | - | fixed; the java marker holds a proxy notice of this machine |
| 665 | task_cache: the setup-* `cache-dependency-path` file is not a key file; deleting the lockfile reuses the pass, | - | Linux | 52b73b8f | - | pj | fixed; repro of the body |
| 666 | task_cache: the step or job `working-directory` is not checked; after the folder is removed, the job reuses it | - | Linux | 9d0eba7a | - | - | fixed; repro of the body |
| 667 | task_cache: a script path with `$GITHUB_WORKSPACE`, `${{ github.workspace }}`, `${{ matrix.X }}` or `$VAR` is  | - | Linux | 81005ec8 b4e88dd0 | - | pj | fixed; repro of the body |
| 668 | task_cache: a custom `shell:` (step or defaults) is not scanned for `$GITHUB_SHA` or host env vars; the job re | - | Linux | 79232a89 | - | pj | fixed; repro of the body |
| 669 | (main only) (Windows) A `%TEMP%` GITHUB_PATH entry is expanded with lci's own TEMP, not the leg's TEMP: a cust | sl-min-tempexp | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 670 | (Windows) A step's `chcp`, or another lci run on the same console that ends, changes the code page of every la | sl-min-cpstep, sl-min-cp | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 673 | (main only) (Windows) A native background process of a Git bash step (`cmd &`, stdout or stderr not redirected | sj-min-gbbg | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 675 | (low) Linux: step processes get oom_score_adj 0 (inherited from lci); the runner gives every step process 500 | sm-min-oom | Linux | 3d52ff01 dabc8349 | - | - | fixed; fixture matches GitHub |
| 676 | (main only) A step that empties RUNNER_TEMP deletes lci's per-leg global git config: a later `git config --glo | sm-min-rtclean | Linux | 377baf10 | - | - | fixed; the step no longer gets `GIT_CONFIG_GLOBAL`, so the guard step ends early |
| 677 | (main only) A job that reads `github.token` gets a gap `vars:GITHUB_TOKEN` ("repository variable not set"), al | sn-min-tokgap | Linux | 87865770 2048b0c6 | - | pf | fixed (no gap); the token is empty without `--secret` |
| 678 | Repository action with a `runs.using` GitHub refuses (`node22`, `node`, `'node24 '`): lci skips it as a gap, j | so-min-using, qa-min-dockimg | Linux | 45584366 485be1a3 | - | pc | fixed; fixture matches GitHub |
| 679 | (low) Pre hook of the 2nd+ call of a repository action: `${{ github.action }}` in `with:`, `env:` and input de | so-min-preact | Linux | 89134f36 9fdbbc65 | - | - | fixed; fixture matches GitHub |
| 680 | (main only) A job `environment:` expression that gives a mapping with a `deployment` key fails the job; GitHub | sp-min-envdeploy | Linux | 110cfa18 | - | - | fixed; neighbour with an empty name differs (`nk_c680.md`) |
| 681 | A local composite action with an inner remote `uses:` that GitHub cannot resolve (bad ref or no action file, a | sq-min-localnest | Linux | 45584366 102c8987 | - | pc | fixed; fixture matches GitHub |
| 682 | (low) Two `uses:` of one action commit under different refs (branch, SHA, `refs/heads/...`) share one action d | sq-min-markref2, sq-min-markref | Linux | 45584366 9f83bc34 | - | - | fixed; fixture matches GitHub |
| 683 | (low, Linux) A symlink in a remote action repository stays a symlink in lci; GitHub's runner gives a regular f | sq-min-symlink | Linux | 45584366 9f83bc34 | - | - | fixed; fixture matches GitHub |
| 684 | (main only) `lci run --failed`: the artifacts of a kept (passed) matrix leg are lost; a later job that downloa | sr-rerun | Linux | ad6eb77d b63521f0 | - | - | fixed; tested by hand: `--failed` with a kept leg, `--no-cache`, `--isolate`, after a commit |
| 685 | (low) actions/cache: a `! path` line gives another cache version than `!path` (GitHub normalizes it): a restor | sr-min-cachebang | Linux | a1729cd0 | - | - | fixed; 31 key and path forms in nk-xcache match |
| 686 | `toJSON` of a `fromJSON` object that holds an out-of-range number (`1e400`) writes the raw text `1e400`; GitHu | su-min-json400 | Linux | 5264ab60 | - | - | fixed; fixture matches GitHub |
| 687 | (low) A NUL character inside an expression string literal makes lci refuse the whole workflow file; GitHub eva | su-min-nul | Linux | 3eb13f91 f73ee946 | - | - | fixed; fixture matches GitHub |
| 688 | (low) Unicode or control whitespace between expression tokens (NBSP, U+3000, \f, \v) makes lci refuse the whol | su-min-ws | Linux | 326fd57b f97b3060 | - | ps | fixed; fixture matches GitHub |
| 689 | A custom shell with `{0}` in its program word (`shell: 'bash{0} {0}'`) runs `bash` in lci; GitHub fails the st | st-min-progfmt | Linux | c4f11e0a ea76d432 | - | - | fixed; two neighbours differ (`nk_c689.md`) |
| 690 | Windows: lci writes `shell: bash`/`sh` step scripts with LF line ends; GitHub writes CRLF, so a step that read | st-min-bashcr | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 691 | (main only) Matrix include/exclude: the string `'true'`/`'false'` matches the boolean in lci; GitHub does not  | ss-min-mxbool2 | Linux | a4a262f9 | - | - | fixed; fixture matches GitHub |
| 692 | An include entry that adds a leg without the `runs-on` matrix key makes lci refuse the whole run (plan error,  | ss-min-incos, ss-min-mxbool | Linux | 650632fc | - | px | fixed; the case of the body is right |
| 693 | (main only) Job `if:`: octal strings above Int32 are read as unsigned numbers (`'0o37777777777' == 4294967295` | ss-min-srvoct | Linux | fa5362ab | - | - | fixed; fixture matches GitHub |
| 694 | (low) Fail-fast cancel annotation: a matrix value character outside the BMP gives two `_` in the configuration | ss-min-ffid | Linux | a4350c69 | - | pq | fixed; ids checked with `--parallel 2` |
| 695 | Reusable call `with:` plain scalars `1_000`, `1_0.5`, `-1_0`, `0x_10`, `2026-10-12` into a string input change | sv-min-us | Linux | 5a4f9555 0e1a365b | - | px | fixed; the case of the body is right |
| 696 | Matrix call: a callee output `${{ jobs.<id>.result }}` is `failure` in lci when any call leg failed; GitHub gi | sv-min-mxout | Linux | 3d52ff01 92333ad9 | - | - | fixed; the case of the body is right |
| 697 | (low) Synthetic `create` payload of a push that creates a branch has `description: null`; GitHub gives the rep | sy-min-create | Linux | 6164784a 7a47213b | - | - | fixed; description filled with `--hosted` only (by design) |
| 698 | (low) Push payload `head_commit` / `commits[]` `author.username` and `committer.username` are `""`; GitHub omi | sy-min-username | Linux | 93601dfc | - | - | fixed; fixture matches GitHub |
| 699 | A job `name:` that is one expression with an object or array value (`${{ matrix.cfg }}`) runs green with the J | sx-min-jnobj | Linux | 1439d03e | - | - | **partly fixed** (`nk_c699.md`): whole contexts (`github`, `github.event`, `needs`, `vars`) as name still run |
| 700 | (low) Linux: `$PWD` in a bash/sh step is the working-directory text as written (`./sub`, `sub/`, `sub/.`, `sub | sx-min-pwd | Linux | 3655f245 | - | - | fixed; fixture matches GitHub |
| 701 | Background steps are refused: `background:`, `wait:` (and `wait-all:`, `cancel:`, `parallel:`) make the workfl | sg-min-bgstep | Linux | fde244dc f2834e44 | - | pb, pn, pq | fixed; fixture matches GitHub |
| 702 | Self-repository `$/` refs: job `uses: $/.github/workflows/x.yml` refused ("no version specified"), step `uses: | sg-min-selfref2, sg-min-selfref | Linux | f8f1892c 780d3318 | - | pc | fixed; fixture matches GitHub |
| 703 | --isolate: each job and matrix leg gets its own github.workspace path (GitHub: one path per run), so absolute  | sg-min-wspath | Linux | 0b789329 | - | nf, nh, pp | fixed; fixture matches GitHub |
| 704 | (main only) `::add-matcher::` fails for a matcher file with a UTF-8 BOM, comments, a trailing comma, single qu | ra-min-mbom | Linux | 84777888 e9342947 | - | ph | fixed; fixture matches GitHub |
| 705 | (main only) A multi-line problem matcher keeps a partial match across an unrelated output line: lci makes an a | ra-min-mstate | Linux | 464d3fcf | - | ph | fixed; fixture matches GitHub |
| 706 | (main only) Problem matchers read output lines with ANSI color codes removed; GitHub matches the raw line, so  | ra-min-mcolor | Linux | 3a1fcf72 7a4bb105 | - | - | fixed; fixture matches GitHub |
| 707 | (main only) Legacy `##[group]`, `##[endgroup]` and `##[debug]` lines are read by problem matchers in lci; GitH | ra-min-mlegacy | Linux | 5bd0d8d8 7a4bb105 | - | - | fixed; fixture matches GitHub |
| 708 | Two problem matchers of one file that both match a line: GitHub uses the last matcher of the file, lci the fir | ra-min-morder | Linux | 7019d195 9fdbbc65 | - | - | fixed; fixture matches GitHub |
| 709 | Problem matcher regexes use Go rules, not .NET: named groups are numbered in another order; `\s`, `.`, `[[:dig | ra-min-mregex | Linux | 84777888 7cadf28e | - | ph | fixed; fixture matches GitHub |
| 710 | (low) A negative annotation `line`, `endLine` or `col` is kept by GitHub; lci reports 0 (no location) | ra-min-negline | Linux | 590dff75 20dcd834 | - | - | fixed; fixture matches GitHub |
| 711 | (low) An annotation `title` longer than 1024 characters: GitHub cuts it to 1024; lci keeps the whole title | ra-ann2 | Linux | 590dff75 | - | ph | fixed; fixture matches GitHub |
| 712 | (low) An annotation message cut at 4096 inside a surrogate pair makes GitHub fail the job and drop its annotat | ra-min-surrogate | Linux | 7932bada a160c0a7 | - | ph, pq | fixed; GitHub loses the job log |
| 713 | A composite action output whose `value:` is an object or array passes as JSON text; GitHub fails the step ("A  | sz-min-outobj | Linux | b96bc096 | - | - | fixed; fixture matches GitHub |
| 714 | A step `uses: ' ./path'` (leading blank) refuses the whole workflow file (5b2d0a9: a gap); GitHub trims the va | sz-min-usestrim | Linux | 72839e05 | - | - | fixed; neighbours in `nk_c1048.md` and `nk_c1112.md` |
| 715 | A step `uses: ./.github/actions/${{ 'pp' }}` (expression in a local path) passes lci's load; GitHub refuses th | sz-min-usesexpr | Linux | b008bd96 40c2d2d5 | - | px | fixed; fixture matches GitHub |
| 716 | (low) Composite step `env:` value that fails to evaluate: GitHub still runs the script (with no step `env:` at | sz-min-envfail | Linux | d16f6ccb dcc16c6e | - | ni | fixed for `run:` and node actions; **too wide for a nested composite action** (nk5) |
| 717 | --isolate: checkout `ref:` with a plain branch or tag name fetches only that ref; actions/checkout fetches eve | rb-min-pfx, rb-min-pfx-x | Linux | 533f8c14 | - | pe | fixed; also with `--isolate` |
| 718 | (low) --isolate: checkout `ref:` of a tag checks out the SHA, not `refs/tags/<tag>`: git says "HEAD detached a | rb-min-pfx | Linux | c9f80c50 | - | pe | fixed; tested with local tags and `--isolate` |
| 719 | (low) --isolate: checkout `repository:` in another letter case keeps lci's canonical origin URL; GitHub sets o | rb-min-repocase | Linux | ed18b1a9 14f24b17 | - | - | fixed; fixture matches GitHub |
| 720 | checkout `repository:` not of the form owner/repo, and (shared) `path:` outside the workspace, are only gaps,  | rb-min-repobad | Linux | 19f05d3c abdb238b | - | - | fixed; fixture matches GitHub |
| 721 | (low, Windows) --isolate: a second checkout of a commit SHA deletes the local branch of the first checkout; on | rb-min-brsha | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 722 | Container and service `options: ''` (empty string) make lci refuse the whole workflow file ("Unexpected value  | rc-copts | Linux | 75336f60 | - | - | fixed; fixture matches GitHub |
| 723 | `cache-mode:` (workflow or job level, GitHub 2026-09-10) makes lci refuse the whole workflow file ("Unknown Pr | rc-cachemode | Linux | 535f944d 05e73406 | - | pe, pj | fixed; fixture matches GitHub |
| 724 | `concurrency` with `queue: max` and `cancel-in-progress: true` runs green in lci; GitHub refuses the file ("Th | rc-qcip | Linux | 05120677 13b8565d | 2026-12-23 | ps | already retested: our comment after the close (expression form of `cancel-in-progress`) |
| 725 | (low) `runs-on: xcode-27` (GitHub-hosted macOS arm64 label, 2026) is a custom label in lci: runs on the host a | rc-labels | Linux | f08f39bb f97b3060 | - | - | fixed; `runner.environment` is self-hosted by design |
| 726 | The workflow lockfile `.github/workflows/actions.lock` (GA 2026-10-28) is ignored: lci runs the moved branch h | rc-lock, rc-lock2 | Linux | ace88a9b b3fc60ac | - | pc | fixed; fixture matches GitHub |
| 727 | (main only) Linux: hashFiles fails on an unreadable directory that the pattern cannot match (`p/*.txt` beside  | rd-min-permsib | Linux | ad6eb77d 1c2a56c7 | - | pm | fixed; tested as a user without root rights |
| 728 | hashFiles ignores an absolute pattern that starts above the workspace (`${{ runner.workspace }}/*/x`, `${{ git | rd-min-absup | Linux | ad6eb77d a284203c | - | - | fixed; fixture matches GitHub |
| 729 | (low, Windows) hashFiles: a drive-relative pattern (`D:t/a.txt`, `D:`) is the workspace on GitHub; lci matches | rd-min-winroot | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 730 | (low) hashFiles: a reversed range `[z-a]` matches the character `z` in lci; minimatch reads the invalid class  | rd-min-revrange | Linux | 79da4063 00cb01de | - | - | fixed; fixture matches GitHub |
| 731 | (Windows) Shell program lookup takes PATHEXT order (`tool.exe` before `tool.cmd`); the runner's WhichUtil take | rf-min-pathext | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 732 | (Windows) An 8.3 short name in the start directory or in TEMP stays in `github.workspace` / `RUNNER_TEMP`; pws | rf-min-short | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 735 | (low, waste) Leg cache: a needed job never hits again while another job rewrites any ignored directory each ru | re-min-stampwaste | Linux | 88857dfb 23064adf | - | - | fixed; 13 cache sequences |
| 736 | (Linux) An assume-unchanged/skip-worktree file whose exec bit changed counts as clean: cache used and stored,  | re-min-flagmode | Linux | 31238501 78d47c35 | - | - | fixed; assume-unchanged and skip-worktree |
| 737 | (main only) (low) `lci run --failed` after a commit reports the matrix legs that passed at the old commit as ` | re-min-failedkeep | Linux | 490dd358 | - | nj, pj | fixed; fixture matches GitHub |
| 738 | Leg cache: `remote_actions: true` set in an ignored `.lci.yml` is not keyed; a shimmed action with a ref GitHu | re-min-shimref | Linux | ea9a4091 | - | - | fixed; second run with the ignored config |
| 739 | (Linux) A background process that writes to its step's stdout over 5 s after the step ended gets EPIPE in lci  | ri-min-latepipe, ri-min-latepipe2 | Linux | 3d52ff01 0951ee5a | - | - | fixed; fixture matches GitHub |
| 740 | (Linux) Shell lookup skips a non-executable file of the shell's name earlier on PATH (GITHUB_PATH); GitHub tak | ri-which | Linux | 3417f4c7 803549a1 | - | - | fixed; fixture matches GitHub |
| 741 | (Linux) After a step timeout, lci kills every process the step left (background, waited children); on GitHub t | ri-tmokill, pe-min-bgkill2, pt-min-ctrleft | Linux | 3d52ff01 b9bd765c | 2026-12-23, 2026-12-23 | pe, pl, pt | already retested: two comments after the close, and #944; confirmed here in a composite step too (nk-xtime t6) |
| 742 | A reusable-workflow call whose `on.workflow_call.outputs` are over 1 MiB in sum fails the call and skips its d | rh-min-callout | Linux | 4c455a8f | - | - | fixed; fixture matches GitHub |
| 743 | With git missing from PATH, `lci run`/`plan` pass as a non-git folder (exit 0, sha ""), and `status` says "not | rj-min-nogit | Linux | b33ecf29 | - | - | fixed for run/plan/status/post/push/watch; `lci hook` left (`nk_c743.md`) |
| 744 | (low) Hints put a user value into a command unquoted (`--event-file` path, `--tag` name) and quote job keys fo | rj-min-hintquote | Linux | 2311d8ae | - | - | fixed; POSIX quoting checked |
| 745 | The failure hint, documented as "the command that prints the whole log", prints only the last 100 lines (`lci  | rj-min-logtail | Linux | 8d46ac5e | - | - | fixed; hint has `--tail 0` |
| 746 | `lci watch`: a run that cannot start gives a `watch.run` error with an empty hint and a final `run.job_failed` | rj-min-watchbreak | Linux | 0a4d6b53 | - | - | fixed; error code and hint present |
| 747 | (low) `lci init` reports a file it cannot write (read-only `AGENTS.md`, a folder without write access) as `int | rj-min-initro | Linux | 2fa2255c | - | nm | fixed for init; `lci hook` has the same error (`nk_c747.md`) |
| 748 | A pull request replay (`--pr`, `--event-file`) ignores a skip marker in the PR head commit: lci runs every pul | rm-head-2, rm-min-skippr | Linux | 13ab1628 13b8565d | - | - | fixed; head commit, `--isolate`, opened and synchronize |
| 749 | (Windows) A secret in `working-directory` leaks in the "does not exist" error: lci turns `/` into `\` (and cle | rk-min-wdpath | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 750 | (main only) (low, Linux) `::add-matcher::` with a secret path that ends in `/`: the "Could not find file" erro | rk-min-matcherslash | Linux | bd0f159f | - | - | fixed; exit code line only |
| 751 | `strategy.max-parallel` outside the Int32 range (`2147483648`, `1e10`, `2147483647.9`, `-2147483649`) runs as  | rn-min-mprt, rn-mpbig | Linux | c7f6667a | - | - | fixed; the case of the body is right |
| 752 | Job `timeout-minutes`/`cancel-timeout-minutes` that fails for one matrix leg: lci fails that leg and runs the  | rn-min-jtmnull | Linux | 59a7c6ec | - | - | fixed; the same rule is missing for `concurrency:` (nk3) |
| 753 | A job timeout or fail-fast cancel stops a running post step whose post-if is the default `always()`; GitHub le | rl-min-postto | Linux | 3d52ff01 396efe1d | - | - | fixed; fixture matches GitHub |
| 754 | (main only) A job timeout while an `if: always()` composite step runs lets its default-`if` inner step run on  | rl-comp2 | Linux | 3d52ff01 5b9724d4 | - | - | fixed; fixture matches GitHub |
| 755 | A job timeout kills a running inner `if: always()` step of a default-`if` composite step; GitHub lets that inn | rl-comp2 | Linux | 3d52ff01 5b9724d4 | - | - | fixed; fixture matches GitHub |
| 756 | setup-python: lci's cached CPython (python-build-standalone) has no stdlib `test` package, so tests that impor | rg-min-stdlibtest | Linux | cad8db57 92e700e9 | - | nd, nl | **not verifiable here**: the test modules come from www.python.org, which the proxy of this machine refuses (host Python was used) |
| 757 | A called workflow whose workflow-level `permissions:` ask for more than the caller grants runs green when each | rq-min-wfperm | Linux | 8feb3bd3 324475e8 | - | pe | fixed; fixture matches GitHub |
| 758 | (main only) (low) Environment name length check (#296) reads `github.job`, which GitHub sees as null: a name o | rp-min-envlen | Linux | c3111804 | - | - | fixed; fixture matches GitHub |
| 759 | (low) A number string with trailing NUL characters (`"12\^@"`) is NaN in lci; GitHub's runner reads it as the  | ru-min-nulnum, ru-min-nulout | Linux | cade3025 00dc9729 | - | - | fixed; fixture matches GitHub |
| 760 | (main only) `continue-on-error` of a failing step that wrote no outputs sees an entry `steps.<own id>` (`{"out | ru-min-selfnull | Linux | fbebb856 | - | - | fixed; fixture matches GitHub |
| 761 | (low) Shared workspace: checkout `submodules: true` with a `.gitmodules` submodule `update = none` is always a | rt-min-subnone | Linux | 0827339d | - | - | fixed; fixture matches GitHub |
| 762 | (main only) lci sets GIT_CONFIG_GLOBAL in every step env (per-leg git config, ADR 0139); simple-git actions su | rr-min-gitcfgenv2, rr-min-gitcfgenv | Linux | 377baf10 | - | nc, pe | fixed; fixture matches GitHub |
| 763 | upload-artifact fails on an unreadable dir or a symlink loop that no `path:` pattern can match (lci walks the  | rw-min-walk | Linux | ad6eb77d 69c9b6c5 | - | pm | fixed; tested as a user without root rights |
| 764 | (low) upload-artifact/merge `delete-merged: true` with a `name` that exists and matches `pattern`: lci deletes | rw-min-mergeself | Linux | 610abc4a 41dc918d | - | pg | fixed; fixture matches GitHub |
| 765 | (low) Artifact shim error texts differ from upload-artifact, download-artifact and merge (wording, case, no `U | rw-msg2 | Linux | f41641b5 98c9851d | - | - | fixed; fixture matches GitHub |
| 766 | setup-java v5.5.0+ shim merges toolchains.xml as v4 did: new toolchain last, same id twice, and `overwrite-set | rv-min-tcmerge | Linux | cb092227 | - | - | fixed; fixture matches GitHub |
| 767 | setup-java v5.5.0+/v6 shim writes the v5.4 settings.xml: `server-*-env-var`, `mvn-server-credentials`, `mvn-mi | rv-min-settings | Linux | bd6fa04e | - | - | fixed; fixture matches GitHub |
| 768 | setup-java v6 shim: an invalid `mvn-server-credentials` or `mvn-mirrors` entry, or a `mvn-toolchain-id` count  | rv-min-badin | Linux | bb8bd9a4 | - | - | fixed (three rows and 23 neighbour inputs on v5 and v6 match); step `sig` of the fixture belongs to #443 (`nk_c443.md`) |
| 769 | setup-java `distribution: jdkfile` passes with the host JDK when `jdk-file`/`jdkFile` is missing, not a file,  | rv-min-jdkfile | Linux | b6bdb029 559ce3c0 | - | - | fixed; fixture matches GitHub |
| 770 | (main only) (low) setup-java v6 shim always adds the java/javac problem matchers; setup-java v6.3.0 adds them  | rv-min-javamatcher | Linux | cb092227 b336545c | - | ph | fixed; fixture matches GitHub |
| 772 | No shim for dtolnay/rust-toolchain and actions/setup-dotnet: Rust and .NET workflows have a gap, or need remot | - | Linux | 6203ec37 c9144d4e | - | nh | fixed; repro of the body |
| 773 | Job `if:` on `github.retention_days`, `secret_source`, `artifact_cache_size_limit` or `repositoryUrl` sees `'' | ro-min-ifctx, ro-min-rnctx | Linux | 576926a8 cebb4c13 | - | - | fixed; fixture matches GitHub |
| 774 | (low) `run-name` is not trimmed: lci keeps end blanks and a block scalar's newline, and uses a blank or `~` ru | ro-min-rntrim | Linux | 17639f1d e1a4c083 | - | - | fixed; fixture matches GitHub |
| 775 | (low) Called job names: callee and caller `name:` parts are not trimmed, an empty part does not fall back to t | ro-min-calledname | Linux | 11a57e12 c4385825 | - | ni | fixed; extra caller row by ADR 0136 |
| 776 | (main only) (low) Default step name `Run <script>` loses the script's trailing blanks; GitHub and 5b2d0a9 keep | ro-min-stepname | Linux | 3418d42f | - | - | fixed; fixture matches GitHub |
| 778 | (Windows) lci started from pwsh 7 passes pwsh's PSModulePath to `shell: powershell` steps: Windows PowerShell  | rx-min-psmodpath | Windows | - | - | nf | left out (Windows/WSL only, or CI of lci) |
| 780 | (low) action.yml root `author:` that is a mapping or a sequence fails the step in lci; GitHub ignores the key  | qa-min-author | Linux | 1ea61d83 70d57735 | - | px | fixed; fixture matches GitHub |
| 782 | Hosted CI on main: 5 tests fail on GitHub runners but pass in lci | - | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 783 | New branch built on commits that only a second git remote has: lci counts them as pushed and skips their path  | qb-base | Linux | b3c9fe85 7140da59 | - | - | fixed; second remote, also renamed |
| 784 | (low) New branch built on a branch that was deleted on GitHub: the stale local `origin/<old>` ref makes lci sk | qb-base | Linux | bfa6d48d 70d57735 | - | - | fixed; unreachable remote falls back to the stale ref |
| 785 | Clone with `--single-branch` or `--depth`: `git push -u` makes no remote-tracking ref, so each later push is p | - | Linux | b3c9fe85 a1fe69e2 | - | - | fixed; with and without `-u` |
| 786 | (low) A renamed file counts as two files toward the 3000-file path-filter limit; GitHub counts it as one, so a | qb-base | Linux | b3c9fe85 c0e3d820 | - | - | fixed; 1600 renames |
| 787 | (main only) A step script that sets its own HOME (export HOME, a subprocess env) keeps lci's GIT_CONFIG_GLOBAL | rz-min-homeexport, rz-min-homewrite2, rz-min-homewrite | Linux | 377baf10 90106887 | - | - | fixed; fixture matches GitHub |
| 788 | --isolate: actions/checkout ignores global git config written by an earlier step (`git config --global core.au | rz-min-cocrlf2 | Linux | 377baf10 ce70c5bc | - | - | **partly fixed** (`nk_c788.md`): `core.autocrlf` and `core.eol` set by a step are still ignored on Linux; hooksPath and other keys right |
| 789 | (main only) A relative custom shell program (`shell: qcw/qcpy {0}`) is not looked up under the PATH entries; G | qc-min-relpath | Linux | 3417f4c7 | - | - | fixed; fixture matches GitHub |
| 790 | (low) A custom shell program name with `?` or `*` (`shell: 'qcp? {0}'`) is a wildcard on GitHub and runs; lci  | qc-min-wild | Linux | 3417f4c7 93f8b00a | - | - | fixed; fixture matches GitHub |
| 791 | actions/cache lookup order: GitHub tries an exact match of every key before any prefix match; lci lets a prefi | qe-min-order2, qe-min-order | Linux | ad6eb77d 64c683b7 | - | - | fixed; 31 key and path forms in nk-xcache match |
| 792 | actions/cache `cache-hit` compares keys with Go `EqualFold`, not `localeCompare` at accent strength: Unicode w | qe-min-lockey2 | Linux | ad6eb77d 27b4f460 | - | - | fixed; 31 key and path forms in nk-xcache match |
| 793 | YAML aliases that expand a workflow over GitHub's 10 MB template memory: GitHub refuses the file ("Maximum obj | qf-min-aliasmem | Linux | febfdeea | - | - | fixed; fixture matches GitHub |
| 794 | Key-path scalar rules skip YAML aliases: `timeout-minutes: *t` runs with `&t 1_0` (GitHub refuses), is refused | qf-min-aliaspath | Linux | b43c51a8 b1f85e3d | - | - | fixed; fixture matches GitHub |
| 795 | An `if:` anchor holding `${{ '-Infinity' }}` gives its aliases the condition text `Infinity`: `env: {E: *c}` i | qf-min-ifalias | Linux | 763bb734 12aa489a | - | - | fixed; fixture matches GitHub |
| 796 | Matrix of reusable-workflow calls: a `workflow_call` output that reads an input whose `with:` value reads `mat | qd-min-mcout, qd-min-mcout2 | Linux | 3d52ff01 92333ad9 | - | - | fixed (also 4 neighbour matrices); a call with only skipped jobs has no outputs (nk1) |
| 797 | (main only) (low) A line written up to 200 ms before `::stop-commands::<token>` is logged with the token maske | qh-min-stopmask | Linux | fb5da065 eed8b65a | - | - | fixed; fixture matches GitHub |
| 798 | (low) `::echo::` and `::add-matcher::` lines over 64 KiB are logged as text and not run: an invalid echo value | qh-min-longcmd | Linux | 5408fb6f a967e599 | - | ph | fixed; the case of the body is right |
| 799 | (low) `::echo::on` is not applied: GitHub then logs each command line (`::set-output ...`, `::add-mask::***`)  | qh-min-echo | Linux | 84777888 1d37a42a | - | ph | fixed; fixture matches GitHub |
| 800 | (Linux) --isolate: a second actions/checkout chmods every file to 0644/0755, also untracked files kept by `cle | qj-min-modes | Linux | 425443f6 345b1858 | - | - | fixed; fixture matches GitHub |
| 801 | --isolate: actions/checkout@v6 with persist-credentials writes the extraheader into `.git/config`; v6 puts it  | qj-min-v6cred | Linux | 98f57159 450c6b25 | - | pe | fixed; fixture matches GitHub |
| 802 | --isolate: the checkout extraheader is never removed (no post step); the GITHUB_TOKEN stays in the kept slot's | qj-min-credpost, qj-min-v6cred | Linux | 674377b8 35138c2c | - | pe, pf | fixed; fixture matches GitHub |
| 803 | (main only) Object filter `.*` over fromJSON text with an object rounds numbers to 15 digits: contains() misse | qk-min-fltnum, qk-min-fltnum2 | Linux | 3db74901 266418d5 | - | - | fixed; fixture matches GitHub |
| 804 | A number literal with a leading zero in its exponent (`1e05`, `1e-05`, `1e00`, `1.5e-07`) refuses the workflow | qk-min-exp | Linux | 65064b06 216d2bf5 | - | - | fixed; fixture matches GitHub |
| 805 | (low) A string index after an object filter on arrays (`fromJSON('[[1,2],[3,4]]').*['1']`) gives `[]`; GitHub  | qk-min-fltidx | Linux | a428c8bb 1ebc1572 | - | na | fixed; fixture matches GitHub |
| 806 | upload-artifact: lci counts the 256-character name limit in code points; GitHub counts UTF-8 bytes, so a non-A | qm-min-namelen | Linux | f0982fc6 98999c61 | - | - | fixed; fixture matches GitHub |
| 807 | upload-artifact: a file whose name is not valid Unicode (Linux: not UTF-8; Windows: a lone surrogate) is uploa | qm-min-badname | Linux | 92feddab a427163e | - | - | fixed; fixture matches GitHub |
| 808 | (low, Windows) upload-artifact / download-artifact: a drive-relative `path:` (`D:q/*.txt`, `D:got`) is joined  | qm-min-drvrel | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 809 | (main only) Push whose payload has no commits (new branch at a known commit, force push back to an ancestor):  | - | Linux | a7bda9ba 72ef3333 | - | - | fixed; repro of the body |
| 810 | Branch push whose new head is another remote branch's head: `base_ref` is null (GitHub `refs/heads/<that branc | - | Linux | bc051c20 2d2437ad | - | - | fixed; repro of the body |
| 811 | (main only) Annotated tag at the head of a branch: `base_ref` is `refs/heads/<branch>`; GitHub gives null (Git | - | Linux | 0620e829 eae03bf5 | - | - | fixed; repro of the body |
| 812 | Job `permissions:` that refuse a write do not hold: a step's `git push` or `gh` call uses the user's host cred | qr-min-hostcred, pe-min-pushcase | Linux | 6dacacbd f7bd9692 | 2026-12-23 | pe | already retested: our comment after the close (other spelling of the URL) |
| 813 | (low) `result.missing_secrets` misses non-constant secret reads: `secrets[matrix.k]`, `secrets[format(...)]`,  | qr-min-secread | Linux | 2b1d9f5d 63d350f4 | - | - | fixed; all four names listed |
| 814 | (Windows) working-directory with a `\\?\` prefix and a non-canonical path (`/`, `.`, `..`, `\\`, trailing dot) | qp-min-wdext | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 815 | hashFiles with a `\\?\` extended-length pattern (`\\?\<workspace>\t\a.txt`, also with `**`) is `''` in lci; Gi | qp-min-hashext | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 816 | hashFiles: an exclusion `!<workspace>\...` with the workspace in another letter case (upper case, lower-case d | qp-min-hashexcl | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 817 | (low, Windows) upload-artifact: `path:` lines whose only common ancestor is the drive upload from the drive ro | qp-min-artdrive | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 818 | (low, Linux) Shell lookup: a GITHUB_PATH entry `<dir>/nope/../gph` is cleaned as text and finds the custom she | qp-min-gpblank | Linux | 6e02a6d3 fbaa3c53 | - | pl | fixed; fixture matches GitHub |
| 819 | (main only) Server `startsWith()`/`endsWith()` (job if:, name:, matrix) compare in lower case; GitHub's server | qo-min-srvfold | Linux | 0d9b8750 c88761c3 | - | - | fixed; fixture matches GitHub |
| 820 | (main only) Server property lookup `fromJSON(...)['key']` misses keys that differ only by K/Ω/Å/ẞ forms; GitHu | qo-min-srvfold | Linux | c88761c3 bc89a684 | - | - | fixed; fixture matches GitHub |
| 821 | Server `==`, `contains(array, x)` and `<` use the runner's ordinal fold; GitHub's server uses Unicode simple c | qo-min-srvfold, qx-min-valfold | Linux | c88761c3 ccf09902 | - | - | fixed; fixture matches GitHub |
| 822 | Server `fromJSON()` (job if:, name:, matrix) accepts NaN, Infinity, hex, 1e400, comments and `undefined`; GitH | qo-min-srvjson | Linux | 6abcb1a3 8a5e05a2 | - | na, pg | fixed, all rows; neighbour `fromJSON('-0.0')` differs (`nk_c594.md`), trailing comma is nk6 |
| 823 | (main only) Server compare reads hex text above Int64 (`'0xFFFFFFFFFFFFFFFF' > 0`) as a number; GitHub's serve | qo-min-srvnum | Linux | 58342a7e 42a93e2d | - | - | fixed; fixture matches GitHub |
| 824 | Server compare reads out-of-range decimal text (`'1e309'`) and lower-case `'infinity'` as numbers; GitHub's se | qo-min-srvnum | Linux | 58342a7e 9e698d05 | - | - | fixed; fixture matches GitHub |
| 825 | Server-evaluated job fields (strategy, timeout-minutes, concurrency, runs-on, environment, call with:/secrets: | qo-min-srvfields | Linux | 021e0871 3c2337ad | - | pg_c184, pi | fixed; the rest are legs for Windows |
| 826 | (main only) A `workflow_call` output whose value text contains a passed secret value is empty in lci; GitHub k | qo-min-calloutsec | Linux | ee221433 6af33e33 | - | pf, ph | fixed; fixture matches GitHub |
| 827 | (low) A job `if:` whose text is a `${{ }}` string literal with a trailing blank, or with `${{` inside it, is r | qo-min-litif | Linux | 37014250 dda44039 | - | - | fixed; name of a job, #965 |
| 828 | (Linux) A shimmed action whose sub-path is in another letter case (`actions/cache/Restore@v4`) runs the shim;  | qu-min-shimcase | Linux | 610ad622 1bf960c1 | - | - | fixed; fixture matches GitHub |
| 829 | (Windows) actions/cache restores a path: segment in its case on disk; GitHub keeps the case written in `path:` | qu-min-cachecase | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 830 | Server `join()` (job name, matrix, job if:) evaluates its separator also for 0 or 1 items or a non-array: a fa | qv-min-joinsep | Linux | 43fc57ac cccc1015 | - | pi | fixed; the case of the body is right |
| 831 | Call `number` input of 16-17 digits: lci rounds a plain `with:` number also for the callee job `if:` (GitHub:  | qv-min-callbig | Linux | 29440acd dc303532 | - | - | fixed; fixture matches GitHub |
| 832 | `--event-file` with a draft release payload (`created`, `edited`, `deleted`) runs the `on: release` workflows; | qs-min-draftrel | Linux | 55190b0a 9068a526 | - | - | fixed; draft created/edited/deleted skipped |
| 833 | `--workflow-run` of a local repository_dispatch run or release/create `--event-file` run: `workflow_run.head_b | qs-min-wrup | Linux | ff01e240 | - | - | fixed; repro of the body |
| 834 | (low) `--workflow-run` of a local release or pull_request_review run: `workflow_run.display_title` is the work | qs-min-wrup | Linux | c12ade59 | - | - | fixed; also null and empty names |
| 835 | Expression length is checked per `${{ }}` part; GitHub checks the whole value as one `format()` expression, so | qt-min-exprwrap | Linux | 7010f62f e5b7384b | - | pi | fixed; one form left: a lone string literal (`nk_c835.md`) |
| 836 | Expression depth: GitHub also counts nested `[ ]` indexes, `!` and `.a.a` property chains toward 50 (at load a | qt-min-exprdepth | Linux | 7010f62f 77b6ef93 | - | pi | fixed; fixture matches GitHub |
| 837 | (low) A YAML value nested exactly 50 levels (lci's count) runs in lci; GitHub refuses the file ("Maximum objec | qt-min-yamldepth2 | Linux | 8b91813e 55db7b86 | - | - | fixed; fixture matches GitHub |
| 838 | Expression memory: `a == b` of two 3 MiB step outputs fails on GitHub (over 10 MB in all); lci checks each val | qt-min-exprmem | Linux | 0d9b8750 cd3b2c92 | - | - | fixed for `==`; `startsWith`/`endsWith`/`contains` left (nk9) |
| 839 | (main only) (low) A concurrency group of exactly 400 characters from an expression fails the job in lci; GitHu | qt-min-cgroup | Linux | d6e3a0f9 7d9440c5 | - | - | fixed for expressions; **a literal group over 400 characters is still accepted** (`nk_c839.md`) |
| 840 | (main only) (low) Dispatch inputs: lci counts UTF-16 code units toward the 65535 limit and refuses 33,000 emoj | qt-min-dispsize | Linux | f1b6976a 34a0ea99 | - | - | fixed; 33000 and 65000 emoji, 65535 refused |
| 841 | Matrix keys: lci matches keys with Unicode simple case folding (`ſ` = `s`, `ς` = `σ`, `İ` ≠ `i`); GitHub lower | qx-min-keyfold | Linux | 717c60b2 a5a5c62d | - | pi | fixed; each file run alone |
| 842 | setup-uv shim adds no `python` problem matcher: a Python traceback in a later step gives an error annotation o | qw-min-uvmatch | Linux | 71abeead b710b197 | - | ph | fixed; fixture matches GitHub |
| 843 | setup-uv `version: ==X.Y.Z` (v5-v7) and `version: vX.Y.Z` (v5-v10) pass in lci; setup-uv downloads that litera | qw-min-uveq, qw-min-uveq2 | Linux | 1db814e0 b8714184 | - | - | fixed; the rest are host uv versions with a gap |
| 844 | setup-bun v1 shim reads `bun-version` as a semver range; v1 sends it to bun.sh/download: `1.4.x`, `^1.4.0` fai | qw-min-bunv1 | Linux | dfcf7420 d932b96d | - | pm | fixed; the rest are host bun versions with a gap (#956 has other forms) |
| 845 | psf/black `@26.12.0` on Python 3.10 (with `version:` of an older black) passes in lci; the action's `main.py`  | qw-min-blacktoml | Linux | 5c37b8bc 8b237ae8 | - | - | fixed |
| 846 | (low) psf/black `version` with leading blanks passes in lci; the action passes the raw input to pip, which ref | qw-min-blackvlead | Linux | 8bfa636b fc1044b2 | - | - | fixed; also 19 inputs of black in nk-xshim |
| 847 | A strategy expression value error found at plan time stops the whole run (exit 2); GitHub fails only that job  | qy-min-stratplan | Linux | cbc6a854 590cf5d1 | - | px | fixed; `defaults.run.shell` left (nk4) |
| 848 | An `env:` key expression that gives the name of another key of the same `env:` (any case) runs; GitHub fails w | qy-min-envkeydup | Linux | a33eb0a1 aa409d41 | - | px | fixed; fixture matches GitHub |
| 849 | `env:` given as one expression: an object member with an empty name (`{"": "e", "QK": "k"}`) runs on Linux; Gi | qy-min-envemptykey | Linux | bd3fbbc4 61478f6c | - | - | fixed; fixture matches GitHub |
| 850 | Composite action step ids of 100 or more characters fail the action in lci; GitHub has no length limit there a | qz-min-cidlen | Linux | 4d6785a3 78203560 | - | - | fixed; fixture matches GitHub |
| 851 | Env, `with:` and job `outputs:` keys equal only in upper case (`QZΣ` + `QZς`) run green in lci; GitHub's runne | qz-min-sigma | Linux | a33eb0a1 db7e7a89 | - | pi | fixed; fixture matches GitHub |
| 852 | (Windows) Env names that differ only by long s or dotless i (`QZS` + `QZſ`, `QZI` + `QZı`) become one variable | qz-min-winenv | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |
| 853 | Filter patterns with a class member that is not an ASCII letter or digit (`[^/]`, `[_]`, `[0-9.]`, `[a-]`, `[^ | pa-min-cls | Linux | 6f80df65 317969fd | - | - | fixed; pa-uni, pa-min-cls, pa-ref2 file by file |
| 854 | (low) `?` or `+` right after `**/` (`docs/**/?x.md`, `docs/**/+x.md`): GitHub refuses the file; lci skips it ( | pa-min-cls | Linux | f7756a03 7a2386c6 | - | - | fixed; pa-uni, pa-min-cls, pa-ref2 file by file |
| 856 | TestFailuresKinds is flaky on GitHub's Windows runner; the log hides the tail | - | Windows | - | - | - | left out (Windows/WSL only, or CI of lci) |

## Filing (orchestrator)
- nk1-nk9 are #1155-#1163. All repeated on e0abca6 and 5b2d0a9. Comments on #443, #594, #653, #680, #689, #699, #743, #747, #788, #835, #839 (closed) and #1048, #1112.
