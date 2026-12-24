#!/usr/bin/env python3
"""Writes findings/issues-mt.json."""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
G = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
CLONE = '''git clone -q --single-branch -b fx/%s https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%s
'''
out = []


def add(key, fx, title, body):
    assert len(title) <= 256, len(title)
    out.append({'key': key, 'fx': fx, 'title': title, 'body': body, 'label': 'bug'})


add('mt1', 'mt-min-names', '(low) `secret_file`, `--secret` and `vars:` take names that GitHub does not let anyone create (`GITHUB_PAT`, `my-registry`): the job gets a value and passes, on GitHub it is always empty (false green)', '''Minimal repository (fixture `mt-min-names`, dummy values):

```yaml
# .lci.yml
secret_file: ci.env          # GITHUB_PAT=dummy-not-a-secret
vars:
  GITHUB_ORG: acme
  my-registry: registry.example.invalid
# .github/workflows/ci.yml
name: names
on: push
jobs:
  clone:
    runs-on: ubuntu-latest
    env:
      PAT: ${{ secrets.GITHUB_PAT }}
      ORG: ${{ vars.GITHUB_ORG }}
      REG: ${{ vars.my-registry }}
    steps:
      - run: echo "DIFF::pat=${PAT:+set} org=$ORG reg=$REG"
      - run: test -n "$PAT" && test -n "$ORG" && test -n "$REG"
```

**Expected (GitHub):** ''' + G + '''51508864978: `clone` fails, `DIFF::pat= org= reg=`. The run shows only that the values are empty. That nobody can set them is not measured: I did not try to create such a secret, and docs.github.com was not reachable from the test machine. From memory, the GitHub documentation says: names of secrets and of variables can hold only `[a-zA-Z0-9_]`, must not start with a number and must not start with the `GITHUB_` prefix. Check that first. Then lci should refuse these names, as it already refuses `A-B` and `1A` in a secret file.

**Actual (lci):** exit 0, `ok: true`, `gaps: []`, `parity.status: complete`, also with `--isolate` and with `--hosted --require-parity`; `DIFF::pat=set org=acme reg=registry.example.invalid`.

- `GITHUB_PAT` is a common name for a personal token. The mistake shows only after the push.
- `secret_file`, `--secret-file` and `--secret NAME` check the letters of a name, but not the `GITHUB_` prefix. `GITHUB_TOKEN` must stay allowed: ADR 0034 uses it.
- `vars:` checks no name at all: `my-registry`, `1A` and `""` load. Two names that differ only in case are refused (#611).

**Likely cause:** `internal/config/secrets.go:secretName` (the name rule, also used for the dotenv files) and `internal/config/config.go:upperVars` (no rule).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mt-min-names   # pushes fx/mt-min-names, runs lci, compares
# or by hand
''' + CLONE % (('mt-min-names',) * 2) + '''lci run --json --no-cache; echo "exit $?"      # exit 0, ok: true, gaps: []
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".
''')

add('mt2', 'mt-min-dangling', '(low) A `.lci.yml` that is a link to a missing file is read as "no configuration", without a word: `hosted: true`, `isolate: true` or `os_policy: strict` is silently off, and a job passes that GitHub fails (false green)', '''Minimal repository (fixture `mt-min-dangling`). `.lci.yml` is a committed link to a shared file. The file moved from `ci/` to `tools/`, the link did not:

```yaml
# .lci.yml -> ci/lci.yml       (missing; tools/lci.yml has "hosted: true")
# .gitignore: dist/
# .github/workflows/ci.yml
name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: mkdir -p dist && echo built > dist/app.txt      # no upload-artifact
  test:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::app=$(cat dist/app.txt 2>/dev/null || echo missing)"
      - run: test -f dist/app.txt
```

**Expected (GitHub):** ''' + G + '''51514222394: `test` fails, `DIFF::app=missing`. lci gives the same result when the link is right. With a broken link it should stop with `config.invalid`: ADR 0021 says that a broken override must not be ignored, a folder in place of `.lci.yml` is `config.invalid`, a missing `secret_file` too, and the same case of a workflow file was #288.

**Actual (lci):** exit 0, `ok: true`, `DIFF::app=built`, `warnings: []`. `lci doctor` and `lci plan` do not name the link either. `os_policy: strict` in the missing file becomes `host` in the same way. That jobs share the work tree without `isolate` is documented; the bug is that the setting which turns this off is lost without a message.

**Likely cause:** `internal/config/config.go:Load`: `errors.Is(err, os.ErrNotExist)` after the read means "no file", but a read through a dangling link gives the same error. An `os.Lstat` of the path tells the two apart.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mt-min-dangling   # pushes fx/mt-min-dangling, runs lci, compares
# or by hand
''' + CLONE % (('mt-min-dangling',) * 2) + '''lci run --json --no-cache; echo "exit $?"        # exit 0: test passes
rm -rf dist
ln -sfn tools/lci.yml .lci.yml
lci run --json --no-cache; echo "exit $?"        # exit 1: test fails, as on GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". With `--isolate` or `--hosted` on the command line the job fails in both, as on GitHub.
''')
json.dump(out, open(os.path.join(D, 'issues-mt.json'), 'w'), indent=1)
print([(x['key'], len(x['title'])) for x in out])
