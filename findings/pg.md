# PG (orchestrator): old-vs-new sweep on Linux

Method: each published fixture runs with lci 138b83f2 and main e0abca6 on one Linux host; where they differ, both are compared
with the recorded GitHub run of the branch head. Driver: not in the repo yet (sweep in progress).

- pg1: called matrix leg names lose their values (main only), see issues-pg.json, fixture `pg-min-calledleg`.
- Comment #184: string input from `${{ -0 }}` lost its sign again (021e0871), fixture `qv-min-callneg0`.
- Comment #659: setup-python keeps no outputs of the version before a blank line, fixture `sf-min-pyplain` inblank7.
- pg2: server `fromJSON` refuses block comments that GitHub accepts (regression since 138b83f2, from #822), fixture `pg-min-srvcomment`, run 51250107330.

## Ruled out
- `vi-min-depupload`: the downloaded Temurin JDK does not trust the CA of the cloud proxy (environment).
- `e-min-conc` q4 `ka` skipped/cancelled: timing; matches with `--parallel 4` on a quiet host.
- `sc-min-callin` c1-c3: already in the #70 comment. `zj-rust-file`: ADR 0191 (RUSTUP_TOOLCHAIN). `sm-min-rtclean`: guard of the fixture.
- `zn-ts-app` `wd`: the workspace folder of this driver has "app" in its name.
- Jobs "only in lci: failure": GitHub makes no job for a refused matrix or strategy; lci lists the job as failed.
- `ze-dotnet` missing/nomatch: #901. `yn-min-java` package_bogus: #55 comment. `zj-rust-dt`: ADR 0191 and a CA variable of the cloud host.
- `uw-min-nodethrow` thrown: see uw.md (output over 64 KiB at process exit). `wl-min-tilde`, `zc-iso2`: folder and branch names.
- `qw-uv`: ADR 0187 (state of the tool cache between two setup-uv steps). `zx-min-gitglobal`: ADR 0175 (global git config is shared during a run). `p-legs` legs_part: order in which the legs end.
- `qt-load1`: #920. `qo-probe2` callout: #914. `qo-fz` oj08, oj26: #916. `qy-mxnull`: ADR 0086 and the leg names of #886. `yn-min-black`: shared workspace.
- `qj-modes`, `yq-min-linkroot`, `zb-min-mixedgit`, `rb-iso-more`, `zc-iso1`, `b-dotnet`: pack files, host folders, branch lists and image env of the host.
- Sweep at 1934 fixtures: 36 new entries. New: `qo-fz2` -> pg3 (server `<`, fixture `pg-min-srvless`). Ruled out:
  `rw-merge` (#764: which artifact stays is not stable on GitHub), `rv-dotnet1`/`rv-dotnet2` (ADR 0191: `cache` of
  setup-dotnet gives a note), `wc-*` (shared temp and workspace), `rd-gen1` `.*` (hashes `.git`), `wl-art2` (known F5),
  `rz-git1`, `rb-iso-refs`, `sf-co`, `y-case`, `rn-nullkey` (host git config and clone name), `*-dotnet`, `*-rust`,
  `xt-py-*`, `rv-java1`, `sf-ver` (blocked hosts, tool versions), `xz-*`, `xd-load1`, `wz-gs4` (ids and token values).
- Sweep at 2207: pg4 (NUL after the last token, fixture `pg-min-nulltoken`), pg5 (blank constant job name, fixture
  `pg-min-blankjobname`). Ruled out: `sn-ctx2`, `uu-probe1`, `tj-*`, `so-r-*`, `sx-vals` wd, `su-r-*` (host paths, clone name, ids),
  `vc-rust-pin` (ADR 0191), `uh-color` (150 s limit under load), `g-isolate-nodets` (interrupted by a cleanup; passes alone).
- Sweep finished (2280 fixtures, 138b83f2 vs e0abca6, Linux). `td-pay1`: main is closer (no empty `username`); `uj-io`, `ur-tools`:
  run ids and ADR 0191. The sweep driver holds paths of one cloud session, so it is not in this repository.
