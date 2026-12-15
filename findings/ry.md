# RY findings: regression sweep of the s*/r* fixtures on main 138b83f2

lci: Windows `lci 0.0.0-dev+138b83f2`, WSL `~/.local/bin/lci 0.0.0-dev+138b83f2` (installed 2026-12-14 15:35 UTC).
The recorded results in `out/<fx>/` were made on abdb238b (Windows) / 6a2dd183 (WSL), same tree. Between
6a2dd183 and 138b83f2 there are 51 commits (most of them fixes of the S/R wave issues).

Method (as SA):
- Selection (`findings/ry_select.py`): fixtures `fixtures/[sr][a-z]-*` with a recorded GitHub result
  (`out/<fx>/gh.json` + `meta.json`), no special publish driver (zl.json/u.json), no heavy toolchain or isolation
  (setup-java/dotnet/ruby/php/perl/beam/zig/deno, terraform, gradle/maven, cargo/rustup, docker/services/container,
  `--isolate`, `--hosted`), old lci run under 600 s, and a MATCH side or a `-min-` name. Order: min + MATCH (55),
  other MATCH (149), min with only DIFF sides (90). 294 picked, 4 left out (see Notes), 290 run.
- Driver `findings/ry_tool.py run <fx>...`: copies `gh.json`/`meta.json` to `out/ry/<fx>/`, runs the harness
  local runner (`harness/local.py`) on Windows and WSL, one run at a time, with the fixture's own `lci_args`
  (`--parallel 1` in all 290), compares against the recorded GitHub result and writes `out/ry/<fx>/report.md`.
  The recorded `out/<fx>/` files are not touched. GitHub was not rerun. Progress: `findings/ry_progress.json`.
  WSL side skipped when WSL lacks a tool (same rule as SA). A failed side is retried once (clone errors).
- New/gone diff lines on DIFF -> DIFF sides were compared after removing work-dir, RUNNER_TEMP and UUID layout.
- Logs: `findings/out_ry_1.log` .. `out_ry_8.log`. Table: `python findings/ry_report.py`.

<!-- findings -->

No new findings. No fixture that matched GitHub on 6a2dd183/abdb238b differs on 138b83f2, except the already
filed main-only regression #680 (sp-min-envdeploy) and repo drift (deleted tags). See Ruled out.

Sides (290 fixtures): MATCH -> MATCH 224, DIFF -> DIFF 216, DIFF -> MATCH 13, MATCH -> DIFF 4 (all explained),
not run 97 (53 with no GitHub job on that OS, 44 WSL tool missing).

## Fixtures

No new fixtures. Every fixture run (old = recorded result, new = 138b83f2):

| fixture | windows old / new | linux old / new | verdict |
|---|---|---|---|
| ra-ann2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-match1 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-min-mbom | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ra-min-mcolor | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-min-mlegacy | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-min-morder | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-min-mregex | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-min-mstate | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-min-negline | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ra-min-surrogate | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ra-sum1 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rb-min-repobad | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rc-anchors | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rc-case | DIFF / DIFF | MATCH / MATCH | same as recorded |
| rc-min-deploy | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rc-newkeys | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rc-node | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-gen2 | MATCH / MATCH | DIFF / DIFF | same as recorded |
| rd-gen3 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-jobctx | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-min-absup | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rd-min-permsib | MATCH / MATCH | DIFF / DIFF | same as recorded |
| rd-min-revrange | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rd-min-winroot | DIFF / DIFF | MATCH / MATCH | same as recorded |
| rd-r-d-hash | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-m-hash | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-tc-min-hashsp | DIFF / MATCH | MATCH / MATCH | fixed: #622 (closed) |
| rd-r-up-hash1 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xd-min-hfoperand | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-big | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-min-astral | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-min-badclass | DIFF / DIFF | MATCH / MATCH | same as recorded |
| rd-r-xs-min-dots | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-min-linkpfx | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-min-rootdir | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-min-tilde | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-min-trim | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rd-r-xs-min-winfold | DIFF / DIFF | MATCH / MATCH | same as recorded |
| rd-r-za-hash | DIFF / DIFF | MATCH / MATCH | same as recorded |
| rf-casepair | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rf-envcase | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| rf-jobs | DIFF / DIFF | MATCH / not run (no GitHub job) | `rt_ab` gone: #642 (closed); `tmp_ab` design |
| rf-min-pathext | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| rf-min-short | MATCH / MATCH | MATCH / not run (no GitHub job) | same as recorded |
| rf-shells | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| rf-shells2 | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| rg-min-bigenv | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| rg-min-stdlibtest | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rh-jo110 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rh-jo50 | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| rh-lim2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rh-min-callout | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rh-min-outorder | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ri-env1 | MATCH / MATCH | DIFF / DIFF | same as recorded |
| ri-min-latepipe | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ri-min-latepipe2 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ri-pctpath | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| ri-sig2 | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| ri-symws | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ri-tmokill | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ri-which | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rk-artifact | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rk-envfile | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| rk-err | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rk-forms | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rk-matrix | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rk-min-matcherslash | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rk-min-wdpath | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rk-ml | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rk-pswidth | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| rk-short | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rk-wdvar | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rl-min-postto | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rn-ffy | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-legerr | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-min-dshnull | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-min-jtmnull | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-min-mprt | DIFF / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-mpbig | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-nullkey | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-str2 | MATCH / MATCH | DIFF / MATCH | fixed: #204 (closed, 1078238b) |
| rn-strat2 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rn-vals | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ro-min-calledname | DIFF / not run (no GitHub job) | DIFF / DIFF | same as the 138b83f2 column of #775 |
| ro-min-ifctx | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ro-min-jnbytes | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ro-min-rnctx | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ro-min-rntrim | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| ro-min-stepname | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ro-rn | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| rp-min-envlen | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rp-min-envlen2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rp-url | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rq-min-oidccall | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rq-min-wfperm | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rr-hatch | MATCH / MATCH | MATCH / MATCH | first run: hatch download timeout (network); rerun MATCH |
| rr-hatch-bug | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rr-ktw | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rr-ktw-bug | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rr-min-gitcfgenv | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rs-cmd1 | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| rs-min-pathdir | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rs-st1 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| rt-min-subnone | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ru-min-nulnum | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ru-min-nulout | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ru-min-selfnull | DIFF / DIFF | DIFF / DIFF | same as recorded |
| rw-min-hashloop | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| rw-min-mergeself | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rw-min-walk | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| rw-misc | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sa-min-fmtmatrix | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sb-anncap | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sb-enc | MATCH / MATCH | DIFF / not run (WSL tool) | same as recorded |
| sb-jout | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sb-min-echo | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sb-min-ord | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sb-min-ord2 | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sb-min-rxover | DIFF / MATCH | DIFF / MATCH | fixed: #650 (closed) |
| sb-node | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sc-load3 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sc-min-bighex | - | - | same as recorded |
| sc-min-callin | - | - | same as recorded |
| sc-min-calltype | - | - | same as recorded |
| sc-min-hexfloat | - | - | same as recorded |
| sc-min-litbool | - | - | same as recorded |
| sc-min-mxtyped | - | - | same as recorded |
| sc-min-nan | - | - | same as recorded |
| sc-min-neginf | - | - | same as recorded |
| sc-min-negstr | - | - | same as recorded |
| sc-min-srverr | - | - | same as recorded |
| sc-min-srvfold | - | - | same as recorded |
| sc-min-srvjson | - | - | same as recorded |
| sc-min-tagint | - | - | same as recorded |
| sc-smoke | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| sd-min-goarch | MATCH / MATCH | DIFF / DIFF | #649 fixed (version gap gone); linux `nodearch`: WSL no node |
| sd-min-nodefile | DIFF / DIFF | DIFF / DIFF | #645 partly: parser fixed; outcomes differ by ADR 0041 gap; WSL no node |
| sd-min-nodein | DIFF / MATCH | DIFF / DIFF | windows fixed: #644; linux: WSL has no node (env) |
| sd-min-nodever | DIFF / MATCH | DIFF / MATCH | fixed: #644 (closed) |
| sd-min-pydef | DIFF / DIFF | DIFF / DIFF | #646 fixed in effect; `pv` = newest cached 3.x (tool cache) |
| sd-min-pyold | DIFF / DIFF | DIFF / DIFF | #646 fixed in effect; `file310_pv` = newest cached 3.x (tool cache) |
| sd-min-pytoml | DIFF / MATCH | DIFF / MATCH | fixed: #647 (closed) |
| se-ev1 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| se-ev2 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| se-graph | MATCH / MATCH | MATCH / MATCH | same as recorded |
| se-min-cipempty | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-cache | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sf-co-min-shared | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-min-archcase | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-min-arthex | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-min-gomodle | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-min-gotcexp | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-min-pipfile | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-min-pyplain | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sf-min-vfcase | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sg-gover | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sg-jwt | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sg-min-bgstep | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sg-min-selfref | DIFF / not run (no GitHub job) | DIFF / DIFF | shape change (linux only): comment candidate #702 |
| sg-min-selfref2 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sj-exit | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sj-gbvar | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sj-min-gbbg | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sj-min-tochild | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sj-tmc | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sj-tmo | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sj-wto | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| sl-console | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-enc | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| sl-envnames | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| sl-envpath | DIFF / DIFF | MATCH / not run (WSL tool) | same + `cp4_cp` (#670, open); paths = layout |
| sl-min-cp | DIFF / MATCH | MATCH / not run (WSL tool) | `py_cp` matched this time; #670 (open) still in sl-min-cpstep |
| sl-min-cpstep | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-min-longshell | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-min-shellprog | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-min-tempexp | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-min-trailsp | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-names | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-shellpath | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sl-wrap | DIFF / DIFF | MATCH / not run (WSL tool) | only improvements; random uuid marker |
| sm-min-oom | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sm-min-rtclean | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sm-min-setsid | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sm-misc | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sm-probe1 | MATCH / MATCH | DIFF / DIFF | `rt_mode` gone: #624 (closed); rest random paths |
| sm-proc | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sm-rtclean | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sn-min-callmp | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sn-min-callmp2 | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sn-min-evpath | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sn-min-outact | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sn-min-rtvars | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sn-min-tokgap | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| so-min-preact | DIFF / DIFF | DIFF / DIFF | same as recorded |
| so-min-using | DIFF / DIFF | DIFF / DIFF | same as recorded |
| so-preenv | MATCH / MATCH | MATCH / MATCH | same as recorded |
| so-r-wi-node | MATCH / MATCH | MATCH / MATCH | same as recorded |
| so-r-wi-proc | MATCH / MATCH | MATCH / MATCH | same as recorded |
| so-r-yg-inputs | MATCH / MATCH | MATCH / MATCH | same as recorded |
| so-r-yg-inputs2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| so-r-yg-rt2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sp-env | MATCH / not run (no GitHub job) | DIFF / DIFF | e01 = #680; e04/e05 now fail as GitHub (#629 fix) |
| sp-min-envdeploy | MATCH / DIFF | MATCH / DIFF | MATCH -> DIFF: open #680 (known main-only regression, 45e5a186) |
| sp-min-envkeys | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sq-js | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sq-min-actref | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sq-min-localnest | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sq-min-markref | DIFF / DIFF | DIFF / DIFF | repo drift (tag fxtag-sq-lw deleted); not checkable |
| sq-min-markref2 | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sq-min-nestfile | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sq-min-symlink | MATCH / MATCH | DIFF / DIFF | same as recorded |
| sq-refs2 | MATCH / DIFF | MATCH / DIFF | MATCH -> DIFF: repo drift (tags fxtag-sq-* deleted) |
| sr-art1 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sr-art2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sr-art4 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sr-cache1 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sr-cache3 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sr-min-cachebang | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sr-pa | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sr-pb | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sr-rerun | MATCH / MATCH | MATCH / MATCH | same as recorded |
| ss-coe | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| ss-ff2 | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| ss-ffann | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ss-min-incos | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ss-min-mxbool2 | DIFF / DIFF | DIFF / DIFF | job name end blank trimmed (#204 fix); rest same |
| ss-min-mxhex2 | DIFF / DIFF | DIFF / DIFF | job name end blank trimmed (#204 fix); rest same |
| ss-min-srvoct | DIFF / DIFF | DIFF / DIFF | same as recorded |
| ss-out | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ss-strat2 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| ss-to | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| st-defs | MATCH / MATCH | MATCH / MATCH | same as recorded |
| st-defx | MATCH / MATCH | MATCH / MATCH | same as recorded |
| st-envpath | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-fake | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-fc | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-fc2 | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-min-bashcr | DIFF / DIFF | MATCH / MATCH | same as recorded |
| st-min-progfmt | DIFF / DIFF | DIFF / DIFF | same as recorded |
| st-r-c-cmds | MATCH / MATCH | MATCH / MATCH | same as recorded |
| st-r-c-envfiles | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-r-c-shells | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-r-d-shells2 | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| st-r-h-exitcodes | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| st-r-h-pwsh-exit | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-r-o-summary | MATCH / MATCH | MATCH / MATCH | same as recorded |
| st-r-th-fc1 | DIFF / MATCH | MATCH / MATCH | fixed: #632 (closed) |
| st-r-th-min-flock | MATCH / MATCH | DIFF / MATCH | fixed: #632 (closed) |
| st-r-th-min-held | DIFF / MATCH | MATCH / not run (WSL tool) | fixed: #632 (closed) |
| st-r-yc-summary | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-r-yy-shells1 | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-r-zg-cmd | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| st-r-zg-pwsh | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| su-min-json400 | DIFF / DIFF | DIFF / DIFF | same as recorded |
| su-min-neg0 | DIFF / DIFF | DIFF / DIFF | same as recorded |
| su-min-nul | DIFF / DIFF | DIFF / DIFF | same as recorded |
| su-min-ws | DIFF / DIFF | DIFF / DIFF | same as recorded |
| su-r-d-expr2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| su-r-j-expr-cmp | MATCH / MATCH | MATCH / MATCH | same as recorded |
| su-r-j-expr-fmt | MATCH / MATCH | MATCH / MATCH | same as recorded |
| su-r-j-expr-json | MATCH / MATCH | MATCH / MATCH | same as recorded |
| su-r-xz-server2 | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| su-r-yw-expr1 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| su-s2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sv-min-mxout | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sv-min-us | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sw-coe | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-comp | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-env2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-env3 | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sw-ids | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-min-envorder | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-misc | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| sw-selfenv | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-skeys | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-tmo2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sw-tmo3 | MATCH / MATCH | MATCH / not run (WSL tool) | same as recorded |
| sw-wd | DIFF / DIFF | MATCH / not run (WSL tool) | same as recorded |
| sw-wd2 | DIFF / DIFF | MATCH / MATCH | same as recorded |
| sx-min-jnobj | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sx-min-pwd | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sx-vals2 | MATCH / MATCH | MATCH / MATCH | same as recorded |
| sy-disp | MATCH / not run (no GitHub job) | MATCH / MATCH | same as recorded |
| sy-min-create | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sy-min-username | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sy-onforms | MATCH / not run (no GitHub job) | DIFF / DIFF | same as recorded |
| sz-min-envfail | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sz-min-outobj | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sz-min-usesexpr | DIFF / DIFF | DIFF / DIFF | same as recorded |
| sz-min-usestrim | DIFF / DIFF | DIFF / DIFF | same as recorded |

## Comment candidates

- **#702** (checked on main 138b83f2): with the #639 fix (3fe0511a), a job `uses: $/.github/workflows/callee.yml`
  no longer stops the whole run, but the self-repository `$/` form is still refused. Fixture `sg-min-selfref`
  (caller.yml: job `call` uses `$/.github/workflows/callee.yml`, job `after` needs it; stepform.yml: a step
  `uses: $/.github/actions/hello`). GitHub runs https://github.com/sankalphs/lci-difftest/actions/runs/49190119373
  and https://github.com/sankalphs/lci-difftest/actions/runs/49190119350: `call / inner`, `after` and `step` all
  succeed, the step's outcome is `success`. lci 138b83f2 (WSL): exit 1, `run.job_failed` "1 invalid workflow
  file(s); 0 of 1 jobs failed": caller.yml is refused (`call / inner` and `after` do not run); stepform.yml runs,
  but the step is skipped as gap `{"id": "action:$/.github/actions/hello", "reason": "skip:unknown-action"}`
  (outcome `skipped`, outputs empty) and the job is green. 6a2dd183 refused the whole run with
  `config.workflow_invalid` (exit 2, no job ran).

## Notes

- Difference gone on 138b83f2 (all these issues are already closed; their fix commits are in 138b83f2):
  - fixed on 138b83f2: #622 (rd-r-tc-min-hashsp, windows)
  - fixed on 138b83f2: #632 (st-r-th-min-flock linux, st-r-th-min-held windows, st-r-th-fc1 windows)
  - fixed on 138b83f2: #204 (rn-str2 linux; job-name end blanks also trimmed in ss-min-mxbool2, ss-min-mxhex2)
  - fixed on 138b83f2: #642 (rf-jobs windows `rt_ab`; `tmp_ab` stays, design per rf.md)
  - fixed on 138b83f2: #624 (sm-probe1 linux `rt_mode`)
  - fixed on 138b83f2: #650 (sb-min-rxover, both OS)
  - fixed on 138b83f2: #644 (sd-min-nodever both OS, sd-min-nodein windows)
  - fixed on 138b83f2: #646 (sd-min-pyold, sd-min-pydef: the deprecated-tag behaviour is fixed; only the cached
    3.x version differs, see Ruled out)
  - fixed on 138b83f2: #647 (sd-min-pytoml, both OS)
  - fixed on 138b83f2: #649 (sd-min-goarch: the `version:actions/setup-go failure:version-mismatch` gap is gone on
    both OS; the harness does not compare gaps, so this was read from `windows.json`/`linux.json`; the linux
    `nodearch` line is WSL without node)
  - fixed on 138b83f2: #639 (sg-min-selfref, linux only: no whole-run stop; the `$/` refusal stays, #702)
- Partly fixed: #645 (sd-min-nodefile). lci now reads the file as each tag does (`@v3.4.1` and `@v4.0.0` read
  `{`), but the Windows `pkg341` and `none400` steps still pass (GitHub fails `Unable to find Node version '{'`):
  lci warns `requested node { ... cannot read the version request "{"`, uses the host node 24 and lists a
  `failure:version-mismatch` gap (probe run on Windows). That is ADR 0041 (mismatch = warning + gap, `--strict`
  fails), the design #55 was closed with, so no comment. Linux `pkg341`/`ext401` now fail because WSL has no node
  to fall back to (environment; the runner has node). 6a2dd183 installed node 18 here and listed no gap.
- Fixed on 138b83f2 for an open issue: none. The min fixtures of the open issues in this set (for example #669
  sl-min-tempexp, #670 sl-min-cpstep, #680, #702, #775) still differ.
- Still differ on 138b83f2 but closed after the build (expected): #671 (sl-min-longshell, sl-names), #672
  (sl-min-shellprog), #674 (sm-min-setsid), all closed 2026-12-14 20:27 UTC.
- Still-DIFF fixtures whose child row names an older closed issue (#60, #65, #93, #104, #150, #162, #239, #241,
  #243, #272, #298, #406, #413, #537, #568, #594) have the same diff lines as on 6a2dd183, which already had those
  fixes; their children reported them (comment candidates or new issues). Not rechecked here.
- sp-min-envdeploy (MATCH -> DIFF, both OS) and sp-env `e01-deploykey`: open #680 (main-only regression from
  45e5a186), now confirmed with the installed 138b83f2 build. sp-env `e04-urlonly` and `e05-matrixonebad` now fail
  in lci; GitHub creates no such jobs and fails the run (closer to GitHub, the #629 fix).
- ro-min-calledname: called job names are now trimmed at the ends only; identical to the 138b83f2 column of
  #775 in ro.md. No new shape.
- sl-min-cp `py_cp` matched this run; sl.md says the code-page diff depends on other lci runs on the console
  (#670). sl-envpath shows `cp4_cp` 437 in this run (#670).
- Left out of the 294 picked: sj-conc2, sj-ff (`--parallel 3` in lci_args), sb-comp (no `--parallel`), sw-tmo
  (recorded Windows side without `--parallel 1`).
- The WSL runs got `GIT_CONFIG_COUNT=1 http.postBuffer=1048576` (brief rule, #571); the stock harness did not set it.
- Network: an ENOTFOUND outage (2026-12-14 ~21:40 IST) and later clone errors (exit 128) failed 33 sides; all
  were rerun (`out_ry_2.log`, `out_ry_8.log`, and the built-in retry).
- Not done: s*/r* fixtures outside the selection (heavy toolchains, `--isolate`, PR/dispatch/tag drivers, no
  recorded GitHub data, old run > 600 s; about 250).
- Left behind: `out/ry/<fx>/` for 290 fixtures (6 MB; user paths redacted), `findings/ry_select.py`,
  `ry_tool.py`, `ry_report.py`, `ry_progress.json`, `findings/out_ry_1..8.log` (about 150 KB). No branches, tags,
  fixtures or GitHub objects were made. Cleaned: all Windows clones (`%TEMP%\ry-scratch`, deleted), WSL
  `~/ry-work`; the lci run dirs lived inside the clones and went with them. `ry_tool.py` reads its WSL kill
  script `rykill.sh` from `%TEMP%\ry-scratch`, which is gone: recreate it (kill every process whose cwd is under
  `~/ry-work`) before a rerun. No lci-slots entry is mine (no `--isolate` runs). The shared lci tool caches are
  kept.

## Checked and matching

224 sides MATCH on both builds. Of the 216 sides that stay DIFF, all but the ones named in Notes and Ruled out
show the same diff lines as recorded (after the path/UUID normalization). See the table in Fixtures.

## Ruled out

- sq-refs2 (MATCH -> DIFF, both OS) and sq-min-markref: repo drift. The tags `fxtag-sq-lw` and `fxtag-sq-ann` are
  no longer on the remote (`git ls-remote` lists only the `fx/sq-actlib*` branches); lci fails `no tag or branch
  of that name` at action resolution, as GitHub would today.
- rr-hatch (linux MATCH -> DIFF in the first run): `pypa/hatch@install` download of hatch 1.18.2 timed out
  (network outage). Rerun: MATCH.
- sd-min-pydef / sd-min-pyold `pv`/`file310_pv` (GitHub 3.15, lci 3.11 Windows / 3.14 WSL): `3.x` takes the newest
  cached python; the runner image caches 3.15, the lci tool caches do not (tool-cache state, as SA uw-duf).
- sd-min-nodein linux `file240` failure: `setup-node@v2.4.0` ignores `node-version-file` and uses the node on
  PATH; WSL has none (environment).
- sl-wrap, sl-envpath, sm-probe1: the only new lines are random UUID temp names and the work-dir layout of this
  driver (`%TEMP%/ry-scratch/work`, `/tmp/lci-temp-0`); the y1/y2 encoding lines that went away came from the SL
  child's own `PYTHONIOENCODING` (sl.md).
- rc-case windows, sa-min-fmtmatrix windows: first run failed to clone (exit 128, network); rerun gives the
  recorded diffs.
