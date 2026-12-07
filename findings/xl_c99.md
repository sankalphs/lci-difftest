Also missing for local actions: the input `deprecationMessage` warning and the `pre` warnings. Fixture `xl-min-deprmsg`.

- OS: both. Fixture: `xl-min-deprmsg` (also `xl-fuzz1` `meta_mn_depr.yml`, `meta_mn_pre.yml`).

```yaml
# .github/actions/d/action.yml
name: d
description: d
inputs:
  old: { description: d, deprecationMessage: "use new" }
  new: { description: d }
runs:
  using: node24
  main: index.js
# workflow step
      - uses: ./.github/actions/d
        with: { old: x }
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47745015395, see
  `out/xl-min-deprmsg/annotations.md`): warning annotation `Input 'old' has been deprecated with message: use new`.
  `report.md` says MATCH because results and markers match; only the annotation differs.
- Actual (lci, both hosts): no warning. lci never reads `deprecationMessage` (no hit in `internal/`).
- Same group: a local node action with `runs.pre` (xl-fuzz1 `meta_mn_pre.yml`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47743506015). GitHub logs a `warning`
  ``pre` execution is not supported for local action from '<path>'`` (two lines). lci logs a `notice`
  `runs.pre is not run: GitHub does not support it for local actions`. Behavior (pre not run, main and post run) matches.
- Likely cause: `internal/workflow/action.go:220` (ActionInput has no deprecation field);
  pre notice in `internal/runner/action.go:385-387`.
- Duplicates: #99 (runner-made annotations missing) lists other runner warnings, not these two.

lci version: 5b2d0a9 (Windows and WSL).
