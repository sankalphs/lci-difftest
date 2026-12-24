#!/usr/bin/env python3
"""AH: the workflow of the shape matrix. ah_gen.py <fixture folder>

Each job is one set of checkout inputs and prints the same git facts. The branch names all begin with fx/ah-, tags with ah-, so
that a run on GitHub (thousands of other branches there) and a local run print the same lines.
"""
import os, sys

BASE = 'fx/ah-shapes-base'
FACTS = r'''
f() { echo "DIFF::$P$1=$2"; }
f head "$(git rev-parse HEAD 2>&1 | tail -1)"
f branch "$(git symbolic-ref -q --short HEAD || echo detached)"
f count "$(git rev-list --count HEAD 2>&1 | tail -1 | cut -c1-60)"
f shallow "$(git rev-parse --is-shallow-repository)$(test -f .git/shallow && sort .git/shallow | cut -c1-7 | paste -sd,)"
f remotes "$(git for-each-ref --format='%(refname)@%(objectname)' refs/remotes | grep -i 'fx/ah-' | sed -E 's#refs/remotes/##;s#@(.{7}).*#@\1#' | paste -sd,)"
f heads "$(git for-each-ref --format='%(refname:short)' refs/heads | paste -sd,)"
f tags "$(git for-each-ref --format='%(refname:short)@%(objecttype)@%(objectname)' refs/tags | grep '^ah-' | sed -E 's#@(.{7})[^@]*$#@\1#' | paste -sd,)"
f other "$(git for-each-ref --format='%(refname)' | grep -vE '^refs/(remotes|heads|tags)/' | paste -sd,)"
f status "$(git status --porcelain 2>&1 | paste -sd,)"
f describe "$(git describe --tags --match 'ah-*' --always --abbrev=40 2>&1 | tail -1)"
f diff "$(git diff --name-only "origin/$BASE...HEAD" 2>&1 | paste -sd, | cut -c1-90)"
f prev "$(git diff --name-only HEAD~1 2>&1 | paste -sd, | cut -c1-60)"
f sub "$(git submodule status 2>&1 | sed -E 's/^(.)([0-9a-f]{7})[0-9a-f]*/\1\2/' | paste -sd,)"
f config "$(git config --local --name-only --list | grep -vE '^(user|core\.(symlinks|ignorecase|precomposeunicode))|extraheader|includeif' | sort | uniq -c | awk '{print $2"*"$1}' | paste -sd,)"
f origin "$(git config --local remote.origin.url)|$(git config --local --get-all remote.origin.fetch)"
f files "$(git ls-files -s | sha1sum | cut -c1-10)"
f disk "$(find . -path ./.git -prune -o \( -type f -o -type l \) -print | grep -v '^./lib/' | LC_ALL=C sort | xargs -d '\n' sha1sum 2>&1 | sha1sum | cut -c1-10)"
f fsck "$(git fsck --connectivity-only 2>&1 | grep -vE '^(notice|dangling|Checking)' | head -3 | paste -sd, | cut -c1-100)"
f log "$(git log --format=%s 2>&1 | paste -sd, | cut -c1-200)"
f state "$(ls .git | grep -iE 'merge_|rebase|cherry|bisect|alternates|orig_head' | paste -sd,)"
'''
JOBS = [  # name, [(version, inputs)...] or a run line, local only
    ('d1', [('v4', '')]), ('d2', [('v6', 'fetch-depth: 2')]), ('d0', [('v7', 'fetch-depth: 0')]),
    ('d1name', [('v5', 'ref: "${{ github.ref_name }}"')]), ('d0name', [('v3', 'ref: "${{ github.ref_name }}", fetch-depth: 0')]),
    ('d2ref', [('v4', 'ref: "${{ github.ref }}", fetch-depth: 2')]), ('d0ref', [('v5', 'ref: "${{ github.ref }}", fetch-depth: 0')]),
    ('d1sha', [('v7', 'ref: "${{ github.sha }}"')]), ('d0sha', [('v6', 'ref: "${{ github.sha }}", fetch-depth: 0')]),
    ('ft1', [('v5', 'fetch-tags: true')]), ('ft2', [('v4', 'fetch-tags: true, fetch-depth: 2')]), ('ft6', [('v6', 'fetch-tags: true')]),
    ('sub1', [('v4', 'submodules: true')]), ('sub0', [('v6', 'submodules: recursive, fetch-depth: 0')]),
    ('sparse', [('v5', 'sparse-checkout: src')]), ('sparse0', [('v7', 'sparse-checkout: "/src/", sparse-checkout-cone-mode: false, fetch-depth: 0')]),
    ('path0', [('v6', 'path: in/ner, fetch-depth: 0')], 'in/ner'), ('nocred', [('v6', 'persist-credentials: false')]),
    ('two10', [('v5', ''), ('v5', 'fetch-depth: 0')]), ('two01', [('v6', 'fetch-depth: 0'), ('v6', '')]),
    ('two00', [('v4', 'fetch-depth: 0'), 'git tag ah-tmp; git branch tmp; echo x > junk.txt', ('v7', 'fetch-depth: 0, clean: false')]),
    ('v2d0', [('v2', 'fetch-depth: 0')]), ('v2d1', [('v2', '')]), ('filt', [('v7', 'filter: "blob:none", fetch-depth: 0')]),
]


def workflow(jobs=JOBS, on='on: [push, pull_request]'):
    o = ['name: ah-shapes', on, 'permissions: {contents: read}', 'env:', '  BASE: ' + BASE, '  FACTS: |']
    o += ['    ' + l for l in FACTS.strip().splitlines()] + ['jobs:']
    for j in jobs:
        o += ['  %s:' % j[0], '    runs-on: ubuntu-latest', '    timeout-minutes: 5', '    steps:']
        for s in j[1]:
            if isinstance(s, str):
                o.append('      - run: ' + s)
            else:
                o.append('      - uses: actions/checkout@' + s[0])
                if s[1]:
                    o.append('        with: {%s}' % s[1])
        o.append('      - run: eval "$FACTS"')
        if len(j) > 2:
            o.append('        working-directory: ' + j[2])
    return '\n'.join(o) + '\n'


if __name__ == '__main__':
    d = os.path.join(sys.argv[1], '.github', 'workflows')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'w.yml'), 'w').write(workflow())
