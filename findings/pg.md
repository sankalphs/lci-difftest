# PG (orchestrator): old-vs-new sweep on Linux

Method: each published fixture runs with lci 138b83f2 and main e0abca6 on one Linux host; where they differ, both are compared
with the recorded GitHub run of the branch head. Driver: not in the repo yet (sweep in progress).

- pg1: called matrix leg names lose their values (main only), see issues-pg.json, fixture `pg-min-calledleg`.
- Comment #184: string input from `${{ -0 }}` lost its sign again (021e0871), fixture `qv-min-callneg0`.
- Comment #659: setup-python keeps no outputs of the version before a blank line, fixture `sf-min-pyplain` inblank7.

## Ruled out
- `vi-min-depupload`: the downloaded Temurin JDK does not trust the CA of the cloud proxy (environment).
- `e-min-conc` q4 `ka` skipped/cancelled: timing; matches with `--parallel 4` on a quiet host.
- `sc-min-callin` c1-c3: already in the #70 comment. `zj-rust-file`: ADR 0191 (RUSTUP_TOOLCHAIN). `sm-min-rtclean`: guard of the fixture.
- `zn-ts-app` `wd`: the workspace folder of this driver has "app" in its name.
- Jobs "only in lci: failure": GitHub makes no job for a refused matrix or strategy; lci lists the job as failed.
- `ze-dotnet` missing/nomatch: #901. `yn-min-java` package_bogus: #55 comment. `zj-rust-dt`: ADR 0191 and a CA variable of the cloud host.
- `uw-min-nodethrow` thrown: see uw.md (output over 64 KiB at process exit). `wl-min-tilde`, `zc-iso2`: folder and branch names.
