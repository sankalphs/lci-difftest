#!/usr/bin/env python3
"""Writes findings/issues-mh.json."""
import json, pathlib
H = pathlib.Path(__file__).resolve().parent
F = H.parent / 'fixtures'
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'


def wf(fx, *names):
    d = F / fx / '.github/workflows'
    return '\n\n'.join(f'`{n}`:\n\n```yaml\n{(d / n).read_text().rstrip()}\n```' for n in names)


def repro(fx, extra=''):
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
# or by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
{extra}lci run --json --no-cache
```
'''


V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04){}. {}\n'
BOTH = '`--isolate` gives the same result. lci 5b2d0a9 behaves the same, so this is not "(main only)".'
out = []


def add(key, fx, title, *parts):
    out.append({'key': key, 'fx': fx, 'title': title, 'body': '\n\n'.join(parts), 'label': 'bug'})


add('mh1', 'mh-min-ctrblank',
    'Job container: a step with a blank in `working-directory` (or `defaults.run.working-directory`) fails on GitHub before the script starts; lci runs it (false green)',
    'Minimal workflow (fixture `mh-min-ctrblank`, the folder `my app/` is in the repository):', wf('mh-min-ctrblank', 'w.yml'),
    f'**Expected (GitHub):** {RUN}51479047636 : `step` and `defaults` fail, `host` (no container) passes. The runner passes the folder to `docker exec --workdir` without quotes, so the part after the blank is taken as the container name: `Error response from daemon: No such container: app` (exit code 1, the script does not start). A folder that a step made in the job, a composite step and a background step fail the same way ({RUN}51482181706, fixture `mh-cm`, `ctr.yml`).',
    '**Actual (lci):** all three jobs pass. A project with a blank in a folder name is green in lci and every container step in that folder fails on GitHub.',
    '**Likely cause:** `internal/executor/docker.go:exec` passes `-w <dir>` as one argument. lci could fail the step with the text of GitHub, or at least give a note, when the container path of the folder has a blank.',
    repro('mh-min-ctrblank'), V.format(', Docker', BOTH))

add('mh2', 'mh-min-ctrpaths',
    'Job container: in a multi-line `path:` of upload-artifact and cache only the first line gets the container path of `${{ runner.temp }}` / `${{ github.workspace }}` on GitHub; lci translates every line (files missing, and a `!` file is uploaded on GitHub)',
    'Minimal workflow (fixture `mh-min-ctrpaths`; the same steps on the host and in `debian:12-slim`):', wf('mh-min-ctrpaths', 'w.yml'),
    f'**Expected (GitHub):** {RUN}51479057176\n\n- `cache` in the container leg: `dist/app.txt dist/secret.key`; `docs/doc.txt` is not in the cache (host leg: all three files).\n- the artifact of the container leg has `__w/_temp/dist/app.txt` and `__w/_temp/dist/secret.key`: `docs` is missing, the file excluded with `!` is uploaded, and the names in the artifact start at `__w/` because the lines have no common parent any more. The host leg has `dist/app.txt docs/doc.txt`.\n\nThe runner replaces the host path only at the start of an input value, so the first line becomes `/__w/_temp/dist` and the other lines stay `/home/runner/work/_temp/...`, which does not exist in the container. With the `!` line first, `if-no-files-found: error` fails on GitHub: `No files were found with the provided path: !src/none` ({RUN}51482181706, `mh-cm`, job `made`), and lci passes.',
    '**Actual (lci):** both legs give the files of the host leg: false green for a missing report or build file, and no sign that GitHub uploads the excluded file (here a key).',
    f'**Likely cause:** the artifact and cache shims resolve each line of `path:` on the host (`internal/shims/artifacts.go`, `internal/shims/cache.go`). For local JavaScript actions lci already applies the prefix rule as GitHub does (fixture `mh-min-ctrwith`, {RUN}51480673070 : same result), so the shims can use the same function for the value of `path:` before it is split into lines. Related: #997 (`container.env` and docker steps).',
    repro('mh-min-ctrpaths'), V.format(', Docker', BOTH))

add('mh3', 'mh-min-callmxname',
    '(main only) A called workflow under a caller matrix: a job `name:` with `needs` stays raw text (`call (a) / test ${{ needs.plan.outputs.v }}`)',
    'Minimal workflow (fixture `mh-min-callmxname`):', wf('mh-min-callmxname', 'w.yml', '_test.yml'),
    f'**Expected (GitHub):** {RUN}51479038034 : jobs `call (a) / test 1.2`, `call (b) / test 1.2`, `plain / test 1.2`.',
    '**Actual (lci):** `call (a) / test ${{ needs.plan.outputs.v }}` and `call (b) / test ${{ needs.plan.outputs.v }}` in the output, result.json and logs. The call without a matrix (`plain`) is right. A name with `needs.<job>.result` stays raw too (fixture `mh-cm2`).',
    '**Likely cause:** `internal/runner/runner.go` (`evalNames`): `if lr.Name != jb.j.Name { continue }` takes a leg whose name is not the raw name as "the plan evaluated it". Under a caller matrix the plan has put the matrix values into the caller part (`call (a) / ...`), so the names differ and the rest is never evaluated.',
    repro('mh-min-callmxname'),
    V.format('', 'lci 5b2d0a9 gives `call / test 1.2`: the expression is evaluated, the matrix value of the caller is not shown. `--isolate` on main gives the same raw text. So the raw text is new on main.'))

add('mh4', 'mh-min-widebranch',
    '(main only) --isolate with `fetch-depth: 0`: one remote branch with a U+3000 or U+00A0 blank in its name makes the checkout of every job fail ("couldn\'t find remote ref")',
    'Minimal workflow (fixture `mh-min-widebranch`):', wf('mh-min-widebranch', 'w.yml'),
    'Git allows the ideographic space (U+3000, the normal space key of a Japanese input method) and the no-break space (U+00A0, from a copied title) in a branch name. One such branch of anybody in the clone (`refs/remotes/origin/*`) is enough.',
    f'**Expected (GitHub):** {RUN}51484989056 : both jobs pass; the repository had two such branches (U+00A0) at that time (`DIFF::wide=2`).',
    '**Actual (lci `--isolate`):** `full` fails in the checkout, `shallow` passes; the default mode passes:\n\n```\ncheckout: git -c protocol.version=2 -c maintenance.auto=false fetch --quiet --prune --no-recurse-submodules --stdin ... : exit status 128: fatal: couldn\'t find remote ref refs/remotes/origin/機能\n```\n\nThe user cannot see from the message which branch is meant, and cannot fix it in the workflow.',
    '**Likely cause:** `internal/shims/fresh.go`: the list of remote branches (`for-each-ref` output) is split with `strings.Fields`, which also splits at U+3000, U+00A0, U+0085 and other Unicode blanks; the first part becomes a refspec that does not exist. Split at `\\n` only. `dropStaleRefs` and `prefixSpecs` in the same file split ref names in the same way. A local branch with such a name does not matter.',
    '''**Repro**

```sh
git clone -q -b fx/mh-min-widebranch https://github.com/sankalphs/lci-difftest.git r && cd r
git update-ref "refs/remotes/origin/機能　一覧" HEAD     # as after a fetch of such a branch (U+3000)
lci run --json --no-cache --isolate
```
''',
    V.format('', 'Three of three runs fail for U+3000 and for U+00A0. lci 5b2d0a9 passes with the same refs, so this is new on main.'))

(H / 'issues-mh.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
print(len(out), [len(x['body']) for x in out])
