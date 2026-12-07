More evidence from differential testing (YD, lci 5b2d0a9, Windows and WSL).

### `${{ github.output }}`, `github.state`, `github.step_summary`, `github.secret_source` and `github.retention_days` are empty in `run:`

- OS: both. Fixture `yd-env`, job `Rt-Job_x`, first run step (expressions inside `run:`, not `env:`, so #59 does
  not apply). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47800672073.

```yaml
      - shell: bash
        run: |
          echo "DIFF::out=$([ '${{ github.output }}' = "$GITHUB_OUTPUT" ] && echo y || echo n)"
          echo "DIFF::ss=${{ github.secret_source }}|rd=${{ github.retention_days }}"
```

| expression | GitHub | lci (Windows and WSL) |
|---|---|---|
| `github.output == $GITHUB_OUTPUT` | `true` | `false` (`github.output` is `""`) |
| `github.state == $GITHUB_STATE` | `true` | `false` |
| `github.step_summary == $GITHUB_STEP_SUMMARY` | `true` | `false` |
| `github.env`, `github.path` in `run:` | equal to the env var | equal (match) |
| `github.secret_source` | `Actions` | `""` |
| `github.retention_days` | `90` | `""` |

- Impact: low. `echo "x=1" >> "${{ github.output }}"` writes to an empty path in lci (bash error) but works on GitHub.
- Likely cause: `internal/runner/step.go:668` puts only `env` and `path` of the step's files into `github.Extra`;
  `output`, `state`, `step_summary` are not added. `retention_days` (`internal/act/model/github_context.go:36`) and
  `secret_source` are never filled.
- Duplicate check: #94 problem 2 names `repositoryUrl`, `repository_visibility`, `artifact_cache_size_limit` only;
  #59 is `github.env/path` in step `env:`. Searches `"github.output"`, `"secret_source"`: none. Suggest a comment on #94.
