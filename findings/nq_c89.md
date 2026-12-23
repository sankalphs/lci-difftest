Checked on main e0abca6 (Linux, Ubuntu 24.04), from a new clone of the fixture branch: an empty value from a context is right, an empty **literal** expression still takes the job default.

```yaml
defaults: {run: {working-directory: sub}}
steps:
  - working-directory: ${{ '' }}
    run: pwd
```

GitHub runs the step in the workspace (`empty_lit=workspace-root`), lci in `sub` (`job-default`). Fixture `n-min-wd-empty`, run https://github.com/sankalphs/lci-difftest/actions/runs/47664204398.

Cause: the literal is already an empty string when `workingDirShown` (`internal/runner/step.go`) sees it (`if raw == "" { continue }`), so it looks like a step without the key. Low.

Repro:

```sh
git clone -q -b fx/n-min-wd-empty https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/n-min-wd-empty
lci run --json --os-policy strict --no-cache
```

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
