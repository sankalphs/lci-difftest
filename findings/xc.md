# xc: regression sweep of waves a..y against lci 5b2d0a9

lci version: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (both 5b2d0a9).
Old results: waves a..y ran on 1bd0c06 or bfbcbe4. Only 14 commits lie between 1bd0c06 and 5b2d0a9
(PR #139 perf commits + merge #933).

## Method

- No re-push. `difftest.py win <fx>`, `linux <fx>`, `compare <fx>` reuse `out/<fx>/meta.json` and the old
  `out/<fx>/gh.json`, so the GitHub side is the same run as before.
- Each fixture ran only when the remote head of `fx/<fx>` was still the `meta.json` sha (all 88 were).
- The old `windows.json`, `linux.json`, `summary.json`, `report.md` are saved in `out/xc-baseline/<fx>/`.
  `out/xc-baseline/<fx>/delta.txt` lists the diff lines that went away (GONE) or came in (NEW), per side.
- Each changed result was checked against a 1bd0c06 build (built from `git archive 1bd0c06`, run through
  `local.py` with `LCI=<binary>`), or against the harness git history.
- Skipped on purpose: k, q, x, u, zl/zo-style fixtures (PRs, dispatch, secrets, helpers), JVM/heavy
  toolchains, side-effect fixtures (`b-min-corepack-leak`, `h-min-setsid-leak`, `h-min-startb`).

## Result

- 88 old fixtures re-run on both hosts. 74 have the same diff lines as before (exact text, per side).
- 14 changed. None is an lci regression:
  - 8: harness change. Exit code -1 is no longer listed (harness commit 6ad1599, after these runs):
    `d-hash`, `d-cache`, `b-node-cachepath`, `f-min-node-json-number`, `f-uv-io`, `d-envfile2`,
    `c-composite`, `a-py-shells`. `a-py-shells` (linux) also lost `pwsh_lastexit`: WSL had no pwsh in wave 1.
  - 1: harness change. `c-context` ran before "local runs on branch" (93d5c56). `github.ref` is now set.
  - 1: environment. `d-unicode` (windows): console code page of the shell that starts the harness (#144).
    The 1bd0c06 build gives the same (or more) diffs today.
  - 1: repo state. `g-isolate-checkout` (both): `fetch-depth: 0` gives 19 tags on lci, 0 on GitHub. The
    lci-difftest repo had no tags when GitHub ran it; it has 19 tags now (`git ls-remote --tags`). The 1bd0c06
    build gives identical linux diffs today.
  - 3: noise. `g-isolate-layout`, `w-winenv2`: random temp dir names (`lci-<n>`) in path markers.
    `g-isolate-nodets` (linux): `join(needs.*.result, ',')` order (#65). 3 runs per build, linux: 5b2d0a9 gave
    2 other orders + 1 GitHub order; 1bd0c06 gave 2 other orders + 1 GitHub order. Random on both builds.
- 1 false alarm found and removed: all Windows legs of batch 2 ran with `PYTHONIOENCODING=utf-8` set in the
  harness shell (steps inherit the host environment). Only `a-py-pytest` (windows) changed (`pyioenc=utf-8`).
  Rerun without the variable: same as before.

## Filed issues: none looks fixed

The re-run fixtures cover these issues. Each keeps the exact old diff lines on both hosts:
#32 #33 #40 #41 #44 #46 #51 #52 #54 #57 #60 #61 #62 #63 #67 #69 #72 #81 #82 #86 #87 #88 #93 #103 #115 #117
#122 #124 #128. (The `f-min-node-json-number` change is only the harness -1 line; the #51 diffs stay.)

## New fixture xc-min-download (curl.exe tool downloads)

The old fixtures used only cached tool versions, so they did not test the new Windows download path
(internal/fetch, System32 curl.exe). `xc-min-download` asks for uncached versions: node 21.7.3, python
3.11.9, go 1.25.1. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47733879852

- windows: MATCH. lci downloaded node 21.7.3 and go 1.25.1 with curl.exe into the tool cache (python 3.11.9
  is the host python, so no Python download ran on Windows: the curl.exe path is covered for node and go
  only). Versions, outputs, npm, pip, and the planted exit 3 all match.
- linux: GitHub setup-python fails: `The version '3.11.9' with architecture 'x64' was not found for Ubuntu
  26.04.` lci installs 3.11.9 and continues. Image availability, already ruled out (findings/f.md, t.md).
- Side effect: tool caches now also hold node 21.7.3 + go 1.25.1 (Windows) and node 21.7.3, python 3.11.9,
  go 1.25.1 (WSL).

## Findings

None. No regression from PR #139 in the swept areas (expressions/act copy, schema/YAML errors, hashFiles and
cache keys, Git Bash without launcher, cmd/pwsh/powershell shells, setup-python fast venv, setup-node/go,
`--isolate` fastFetch (a slot scrub after reuse is not shown: each run uses a fresh clone), checkout HEAD from ref files, artifacts, env files, masks, matrix).

## Old vs new

| fixture | old diffs (win/linux) | new diffs (win/linux) | delta | issues | explanation |
|---|---|---|---|---|---|
| a-go-env | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| a-min-gotoolchain-v5 | w 1 / l 1 | w 1 / l 1 | same | #40 | same diff lines |
| a-min-uv-cache | w 5 / l 5 | w 5 / l 5 | same | #41 | same diff lines |
| a-py-pytest | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| a-py-setup | w 1 / l 2 | w 1 / l 2 | same |  | same diff lines |
| a-py-shells | w MATCH / l 2 | w MATCH / l MATCH | changed |  | harness exit -1 + WSL had no pwsh in wave 1 (environment) |
| a-py-uv | w 4 / l 4 | w 4 / l 4 | same |  | same diff lines |
| b-min-remote-cache | w MATCH / l MATCH | w MATCH / l MATCH | same | #44 | same diff lines |
| b-node-cachepath | w 1 / l 1 | w MATCH / l MATCH | changed |  | harness: exit -1 no longer listed |
| b-node-test | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| c-composite | w 3 / l 3 | w 3 / l 3 | changed |  | harness: exit -1 no longer listed (lci list now []) |
| c-context | w 26 / l 26 | w 17 / l 17 | changed |  | harness: old run before "local runs on branch" (93d5c56); ref now set |
| c-expr | w 1 / l 1 | w 1 / l 1 | same |  | same diff lines |
| c-ifs | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| c-min-action-local | w 5 / l 5 | w 5 / l 5 | same | #33 | same diff lines |
| c-min-mask-encoded | w 3 / l 3 | w 3 / l 3 | same | #32 | same diff lines |
| c-shells | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| d-cache | w 1 / l 1 | w MATCH / l MATCH | changed |  | harness: exit -1 no longer listed |
| d-envfile2 | w 1 / l 1 | w MATCH / l MATCH | changed |  | harness: exit -1 no longer listed |
| d-hash | w 1 / l 1 | w MATCH / l MATCH | changed |  | harness: exit -1 no longer listed (6ad1599) |
| d-min-negzero | w 8 / l 8 | w 8 / l 8 | same | #60 | same diff lines |
| d-min-stdin | w 5 / l 1 | w 5 / l 1 | same | #61 | same diff lines |
| d-path | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| d-shells2 | w 3 / l MATCH | w 3 / l MATCH | same |  | same diff lines |
| d-unicode | w MATCH / l MATCH | w 4 / l MATCH | changed |  | environment: console code page of the harness shell (#144); 1bd0c06 build gives the same diffs today |
| e-branches | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| e-invalid | w 1 / l 1 | w 1 / l 1 | same |  | same diff lines |
| e-min-ignore-neg | w 1 / l 1 | w 1 / l 1 | same | #46 | same diff lines |
| f-min-node-json-number | w 3 / l 3 | w 2 / l 2 | changed | #51 | harness: exit -1 no longer listed; #51 diffs stay |
| f-min-py-location | w 6 / l MATCH | w 6 / l MATCH | same | #52 | same diff lines |
| f-min-py-pipcache-post | w 1 / l MATCH | w 1 / l MATCH | same | #57 | same diff lines |
| f-min-py-twice | w 1 / l 1 | w 1 / l 1 | same | #54 | same diff lines |
| f-uv-io | w 5 / l 5 | w 4 / l 4 | changed |  | harness: exit -1 no longer listed |
| g-isolate-checkout | w 12 / l 17 | w 13 / l 18 | changed |  | repo state: lci-difftest now has 19 tags (GitHub run had 0); 1bd0c06 build gives identical diffs |
| g-isolate-layout | w 8 / l 12 | w 8 / l 12 | changed |  | noise: random temp dir name (lci-<n>) |
| g-isolate-nodets | w MATCH / l MATCH | w MATCH / l 1 | changed |  | noise: needs.*.result order (#65) |
| g-min-co-config | w 1 / l 4 | w 1 / l 4 | same | #69 | same diff lines |
| g-min-co-ref-sha | w 5 / l 5 | w 5 / l 5 | same | #67 | same diff lines |
| g-min-co-ref-sha-iso | w 5 / l 5 | w 5 / l 5 | same |  | same diff lines |
| h-cmd | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| h-exitcodes | w 1 / l MATCH | w 1 / l MATCH | same |  | same diff lines |
| h-git | w MATCH / l 2 | w MATCH / l 2 | same |  | same diff lines |
| h-min-signal-exit | w MATCH / l 2 | w MATCH / l 2 | same | #72 | same diff lines |
| h-pwsh-exit | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| h-signal | w 1 / l 2 | w 1 / l 2 | same |  | same diff lines |
| h-steptimeout | w 1 / l 2 | w 1 / l 2 | same |  | same diff lines |
| i-comp-js | w 4 / l 4 | w 4 / l 4 | same |  | same diff lines |
| i-min-action-path | w 2 / l 2 | w 2 / l 2 | same | #63 | same diff lines |
| i-min-node20 | w 1 / l 1 | w 1 / l 1 | same | #62 | same diff lines |
| j-expr-json | w 41 / l 41 | w 41 / l 41 | same |  | same diff lines |
| j-job-feat | w 4 / l 1 | w 4 / l 1 | same |  | same diff lines |
| j-min-fromjson-lenient | w 5 / l 5 | w 5 / l 5 | same | #81 | same diff lines |
| j-min-num-literals | w 2 / l 2 | w 2 / l 2 | same | #82 | same diff lines |
| j-mx-ff | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| l-art-layout-iso | w 1 / l 1 | w 1 / l 1 | same |  | same diff lines |
| l-cache-edge | w 3 / l 1 | w 3 / l 1 | same |  | same diff lines |
| l-cache-edge-iso | w 3 / l 1 | w 3 / l 1 | same |  | same diff lines |
| l-co-content | w 6 / l MATCH | w 6 / l MATCH | same |  | same diff lines |
| l-co-content-iso | w 6 / l MATCH | w 6 / l MATCH | same |  | same diff lines |
| l-co-sparse-iso | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| l-min-cache-crossos | w 2 / l MATCH | w 2 / l MATCH | same | #87 | same diff lines |
| l-min-cache-keycase | w 2 / l 2 | w 2 / l 2 | same | #86 | same diff lines |
| m-ctx | w 141 / l 143 | w 141 / l 143 | same |  | same diff lines |
| m-hash | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| m-min-tojson-esc | w 2 / l 2 | w 2 / l 2 | same | #93 | same diff lines |
| n-defshell | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| n-envenc | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| n-min-shellcase | w 4 / l 2 | w 4 / l 2 | same | #88 | same diff lines |
| n-wd | w 4 / l 1 | w 4 / l 1 | same |  | same diff lines |
| o-summary | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| p-legs | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| r-anchors | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| r-bom | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| r-min-seconddoc | w 3 / l 3 | w 3 / l 3 | same | #103 | same diff lines |
| r-yamlerr | w 9 / l 9 | w 9 / l 9 | same |  | same diff lines |
| s-make | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| s-min-sigpipe | w MATCH / l 7 | w MATCH / l 7 | same | #115 | same diff lines |
| t-min-go-output-switch | w 1 / l 1 | w 1 / l 1 | same | #117 | same diff lines |
| v-logs | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| v-mxiff | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| v-size70k | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| v-xdep48 | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| v-xlen20k | w MATCH / l MATCH | w MATCH / l MATCH | same |  | same diff lines |
| w-min-prepend | w 1 / l 1 | w 1 / l 1 | same | #124 | same diff lines |
| w-min-utf16 | w 4 / l 4 | w 4 / l 4 | same | #122 | same diff lines |
| w-path | w 4 / l 4 | w 4 / l 4 | same |  | same diff lines |
| w-winenv2 | w 5 / l 3 | w 5 / l 3 | changed |  | noise: random temp dir name in a path marker |
| y-min-case | w 3 / l 3 | w 3 / l 3 | same | #128 | same diff lines |

## Fixtures run (new results, 5b2d0a9)

| fixture | windows | linux |
|---|---|---|
| a-go-env | MATCH | MATCH |
| a-min-gotoolchain-v5 | 1 diffs | 1 diffs |
| a-min-uv-cache | 5 diffs | 5 diffs |
| a-py-pytest | MATCH | MATCH |
| a-py-setup | 1 diffs | 2 diffs |
| a-py-shells | MATCH | MATCH |
| a-py-uv | 4 diffs | 4 diffs |
| b-min-remote-cache | MATCH | MATCH |
| b-node-cachepath | MATCH | MATCH |
| b-node-test | MATCH | MATCH |
| c-composite | 3 diffs | 3 diffs |
| c-context | 17 diffs | 17 diffs |
| c-expr | 1 diffs | 1 diffs |
| c-ifs | MATCH | MATCH |
| c-min-action-local | 5 diffs | 5 diffs |
| c-min-mask-encoded | 3 diffs | 3 diffs |
| c-shells | MATCH | MATCH |
| d-cache | MATCH | MATCH |
| d-envfile2 | MATCH | MATCH |
| d-hash | MATCH | MATCH |
| d-min-negzero | 8 diffs | 8 diffs |
| d-min-stdin | 5 diffs | 1 diffs |
| d-path | MATCH | MATCH |
| d-shells2 | 3 diffs | MATCH |
| d-unicode | 4 diffs | MATCH |
| e-branches | MATCH | MATCH |
| e-invalid | 1 diffs | 1 diffs |
| e-min-ignore-neg | 1 diffs | 1 diffs |
| f-min-node-json-number | 2 diffs | 2 diffs |
| f-min-py-location | 6 diffs | MATCH |
| f-min-py-pipcache-post | 1 diffs | MATCH |
| f-min-py-twice | 1 diffs | 1 diffs |
| f-uv-io | 4 diffs | 4 diffs |
| g-isolate-checkout | 13 diffs | 18 diffs |
| g-isolate-layout | 8 diffs | 12 diffs |
| g-isolate-nodets | MATCH | 1 diffs |
| g-min-co-config | 1 diffs | 4 diffs |
| g-min-co-ref-sha | 5 diffs | 5 diffs |
| g-min-co-ref-sha-iso | 5 diffs | 5 diffs |
| h-cmd | MATCH | MATCH |
| h-exitcodes | 1 diffs | MATCH |
| h-git | MATCH | 2 diffs |
| h-min-signal-exit | MATCH | 2 diffs |
| h-pwsh-exit | MATCH | MATCH |
| h-signal | 1 diffs | 2 diffs |
| h-steptimeout | 1 diffs | 2 diffs |
| i-comp-js | 4 diffs | 4 diffs |
| i-min-action-path | 2 diffs | 2 diffs |
| i-min-node20 | 1 diffs | 1 diffs |
| j-expr-json | 41 diffs | 41 diffs |
| j-job-feat | 4 diffs | 1 diffs |
| j-min-fromjson-lenient | 5 diffs | 5 diffs |
| j-min-num-literals | 2 diffs | 2 diffs |
| j-mx-ff | MATCH | MATCH |
| l-art-layout-iso | 1 diffs | 1 diffs |
| l-cache-edge | 3 diffs | 1 diffs |
| l-cache-edge-iso | 3 diffs | 1 diffs |
| l-co-content | 6 diffs | MATCH |
| l-co-content-iso | 6 diffs | MATCH |
| l-co-sparse-iso | MATCH | MATCH |
| l-min-cache-crossos | 2 diffs | MATCH |
| l-min-cache-keycase | 2 diffs | 2 diffs |
| m-ctx | 141 diffs | 143 diffs |
| m-hash | MATCH | MATCH |
| m-min-tojson-esc | 2 diffs | 2 diffs |
| n-defshell | MATCH | MATCH |
| n-envenc | MATCH | MATCH |
| n-min-shellcase | 4 diffs | 2 diffs |
| n-wd | 4 diffs | 1 diffs |
| o-summary | MATCH | MATCH |
| p-legs | MATCH | MATCH |
| r-anchors | MATCH | MATCH |
| r-bom | MATCH | MATCH |
| r-min-seconddoc | 3 diffs | 3 diffs |
| r-yamlerr | 9 diffs | 9 diffs |
| s-make | MATCH | MATCH |
| s-min-sigpipe | MATCH | 7 diffs |
| t-min-go-output-switch | 1 diffs | 1 diffs |
| v-logs | MATCH | MATCH |
| v-mxiff | MATCH | MATCH |
| v-size70k | MATCH | MATCH |
| v-xdep48 | MATCH | MATCH |
| v-xlen20k | MATCH | MATCH |
| w-min-prepend | 1 diffs | 1 diffs |
| w-min-utf16 | 4 diffs | 4 diffs |
| w-path | 4 diffs | 4 diffs |
| w-winenv2 | 5 diffs | 3 diffs |
| y-min-case | 3 diffs | 3 diffs |
| xc-min-download | MATCH | 10 diffs |
