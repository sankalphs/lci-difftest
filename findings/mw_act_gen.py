#!/usr/bin/env python3
"""Writes fixtures/mw-act1: one failing call of a shimmed action per job (what does the action say, what does lci say?)."""
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/fixtures/mw-act1/'
C = {
 # setup-node
 'node-novermatch': ('actions/setup-node@v6', {'node-version': '99.1.2'}), 'node-badver': ('actions/setup-node@v6', {'node-version': 'abc'}),
 'node-file-missing': ('actions/setup-node@v6', {'node-version-file': 'nope.nvmrc'}), 'node-file-empty': ('actions/setup-node@v6', {'node-version-file': 'empty.txt'}),
 'node-cache-bad': ('actions/setup-node@v6', {'node-version': '22', 'cache': 'npmm'}), 'node-cache-nolock': ('actions/setup-node@v6', {'node-version': '22', 'cache': 'npm'}),
 'node-cache-dep': ('actions/setup-node@v6', {'node-version': '22', 'cache': 'npm', 'cache-dependency-path': 'x/package-lock.json'}), 'node-cache-pnpm': ('actions/setup-node@v6', {'node-version': '22', 'cache': 'pnpm'}),
 'node-latest-bool': ('actions/setup-node@v6', {'node-version': '22', 'check-latest': 'maybe'}), 'node-registry': ('actions/setup-node@v6', {'node-version': '22', 'registry-url': 'not a url'}),
 'node-arch': ('actions/setup-node@v6', {'node-version': '22', 'architecture': 'mips'}),
 # setup-python
 'py-novermatch': ('actions/setup-python@v6', {'python-version': '3.99'}), 'py-badver': ('actions/setup-python@v6', {'python-version': 'three'}),
 'py-file-missing': ('actions/setup-python@v6', {'python-version-file': '.python-version'}), 'py-cache-bad': ('actions/setup-python@v6', {'python-version': '3.12', 'cache': 'pipp'}),
 'py-cache-nofile': ('actions/setup-python@v6', {'python-version': '3.12', 'cache': 'pip'}), 'py-cache-poetry': ('actions/setup-python@v6', {'python-version': '3.12', 'cache': 'poetry'}),
 'py-cache-dep': ('actions/setup-python@v6', {'python-version': '3.12', 'cache': 'pip', 'cache-dependency-path': 'x/req.txt'}), 'py-float': ('actions/setup-python@v6', {'python-version': '3.1'}),
 'py-pipver': ('actions/setup-python@v6', {'python-version': '3.12', 'pip-version': 'abc'}), 'py-install': ('actions/setup-python@v6', {'python-version': '3.12', 'pip-install': '-r nope.txt'}),
 # setup-go
 'go-novermatch': ('actions/setup-go@v6', {'go-version': '1.99'}), 'go-badver': ('actions/setup-go@v6', {'go-version': 'go'}), 'go-file-missing': ('actions/setup-go@v6', {'go-version-file': 'x/go.mod'}),
 'go-file-empty': ('actions/setup-go@v6', {'go-version-file': 'empty.txt'}), 'go-none': ('actions/setup-go@v6', {}),
 # setup-java
 'java-nodist': ('actions/setup-java@v5', {'java-version': '21'}), 'java-nover': ('actions/setup-java@v5', {'distribution': 'temurin'}), 'java-baddist': ('actions/setup-java@v5', {'java-version': '21', 'distribution': 'temurinn'}),
 'java-badver': ('actions/setup-java@v5', {'java-version': 'abc', 'distribution': 'temurin'}), 'java-novermatch': ('actions/setup-java@v5', {'java-version': '99', 'distribution': 'temurin'}),
 'java-cachebad': ('actions/setup-java@v5', {'java-version': '21', 'distribution': 'temurin', 'cache': 'mvn'}), 'java-cachenofile': ('actions/setup-java@v5', {'java-version': '21', 'distribution': 'temurin', 'cache': 'gradle'}),
 'java-file-missing': ('actions/setup-java@v5', {'java-version-file': '.java-version', 'distribution': 'temurin'}), 'java-pkg': ('actions/setup-java@v5', {'java-version': '21', 'distribution': 'temurin', 'java-package': 'jdkk'}),
 # cache, artifacts
 'cache-comma': ('actions/cache@v5', {'path': 'x', 'key': 'a,b'}), 'cache-long': ('actions/cache@v5', {'path': 'x', 'key': 'k' * 513}), 'cache-nokey': ('actions/cache@v5', {'path': 'x'}),
 'cache-nopath': ('actions/cache@v5', {'key': 'x'}), 'cache-emptykey': ('actions/cache@v5', {'path': 'x', 'key': ''}), 'cache-emptypath': ('actions/cache@v5', {'path': '', 'key': 'x'}),
 'cache-miss': ('actions/cache@v5', {'path': 'x', 'key': 'mw-none', 'fail-on-cache-miss': 'true'}), 'cache-restkey': ('actions/cache@v5', {'path': 'x', 'key': 'a', 'restore-keys': 'b,c'}),
 'cache-many': ('actions/cache@v5', {'path': 'x', 'key': 'a', 'restore-keys': '|\n' + ''.join(f'            k{i}-\n' for i in range(11))}),
 'cr-miss': ('actions/cache/restore@v5', {'path': 'x', 'key': 'mw-none', 'fail-on-cache-miss': 'true'}),
 'up-none': ('actions/upload-artifact@v6', {'path': 'nope/**', 'if-no-files-found': 'error'}), 'up-nopath': ('actions/upload-artifact@v6', {'name': 'x'}), 'up-badif': ('actions/upload-artifact@v6', {'path': 'app.txt', 'if-no-files-found': 'fail'}),
 'up-name': ('actions/upload-artifact@v6', {'path': 'app.txt', 'name': 'a:b'}), 'up-name2': ('actions/upload-artifact@v6', {'path': 'app.txt', 'name': 'a/b'}), 'up-ret': ('actions/upload-artifact@v6', {'path': 'app.txt', 'retention-days': 'abc'}),
 'up-comp': ('actions/upload-artifact@v6', {'path': 'app.txt', 'compression-level': '12'}), 'dl-none': ('actions/download-artifact@v7', {'name': 'mw-none'}), 'dl-ids': ('actions/download-artifact@v7', {'artifact-ids': 'abc'}),
 'dl-both': ('actions/download-artifact@v7', {'name': 'x', 'artifact-ids': '12'}), 'dl-ids2': ('actions/download-artifact@v7', {'artifact-ids': '1234567'}),
 # checkout
 'co-ref': ('actions/checkout@v5', {'ref': 'no-such-branch-mw'}), 'co-path': ('actions/checkout@v5', {'path': '../outside'}), 'co-repo': ('actions/checkout@v5', {'repository': 'justname'}), 'co-depth': ('actions/checkout@v5', {'fetch-depth': 'x'}),
 'co-sha': ('actions/checkout@v5', {'ref': '0123456789012345678901234567890123456789'}),
 # uv, bun, dotnet
 'uv-ver': ('astral-sh/setup-uv@v7', {'version': '99.0.0'}), 'uv-badver': ('astral-sh/setup-uv@v7', {'version': 'abc'}), 'uv-file': ('astral-sh/setup-uv@v7', {'version-file': 'nope.toml'}), 'uv-cachebool': ('astral-sh/setup-uv@v7', {'enable-cache': 'maybe'}),
 'bun-ver': ('oven-sh/setup-bun@v2', {'bun-version': '99.0.0'}), 'bun-badver': ('oven-sh/setup-bun@v2', {'bun-version': 'abc'}), 'bun-file': ('oven-sh/setup-bun@v2', {'bun-version-file': 'nope.json'}),
 'dn-badver': ('actions/setup-dotnet@v5', {'dotnet-version': 'abc'}), 'dn-global': ('actions/setup-dotnet@v5', {'global-json-file': 'nope.json'}), 'dn-qual': ('actions/setup-dotnet@v5', {'dotnet-version': '8.0.x', 'dotnet-quality': 'good'}),
}
os.makedirs(R + '.github/workflows', exist_ok=True)
o = ['on: push', 'jobs:']
for k, (u, w) in C.items():
    o += [f'  {k}:', '    runs-on: ubuntu-latest', '    timeout-minutes: 5', '    steps:'] + ([] if k.startswith('co-') else ['      - uses: actions/checkout@v5']) + [f'      - uses: {u}'] + (['        with:'] if w else [])
    for a, b in w.items(): o.append(f'          {a}: ' + (b.rstrip('\n') if b.startswith('|') else "'" + b + "'"))
    o += ['      - if: always()', '        run: echo "DIFF::' + k + '.job=${{ job.status }}"']
open(R + '.github/workflows/act.yml', 'w').write('\n'.join(o) + '\n'); open(R + 'app.txt', 'w').write('app\n'); open(R + 'empty.txt', 'w').write('')
print(len(C))
