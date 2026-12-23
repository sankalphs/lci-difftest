"""Systematic mutation generator. gen(seed_name) yields (case id, yaml text); case id = seed|path|mutation."""
import yaml

SEEDS = {
'job': '''
name: w
run-name: rn
on:
  push:
    branches: [main, 'fx/**']
    paths-ignore: [zz]
description: d
permissions: {contents: read}
cache-mode: read
env: {A: a, B: 1}
defaults: {run: {shell: bash, working-directory: .}}
concurrency: {group: g, cancel-in-progress: false, queue: single}
jobs:
  n0:
    runs-on: ubuntu-latest
    steps: [{run: 'true'}]
  j1:
    name: jn
    needs: [n0]
    if: 'true'
    runs-on: [ubuntu-latest]
    timeout-minutes: 5
    cancel-timeout-minutes: 5
    continue-on-error: false
    permissions: {contents: read, issues: none}
    cache-mode: read
    env: {J: j}
    environment: {name: e1, url: 'http://x', deployment: false}
    concurrency: {group: jg, cancel-in-progress: true}
    outputs: {o: x}
    defaults: {run: {shell: bash, working-directory: .}}
    snapshot: {image-name: im, version: '1.*', if: 'true'}
    strategy:
      fail-fast: false
      max-parallel: 2
      matrix:
        os: [a, b]
        v: [1, 2]
        include: [{os: a, extra: q}, {os: c}]
        exclude: [{os: b, v: 2}]
    container:
      image: alpine
      options: --cpus 1
      env: {C: c}
      ports: [80, '81:81']
      volumes: ['/a:/b']
      credentials: {username: u, password: '${{ secrets.P }}'}
    services:
      s1:
        image: alpine
        options: --cpus 1
        env: {C: c}
        ports: [80]
        volumes: ['/a:/b']
        credentials: {username: u, password: '${{ secrets.P }}'}
        entrypoint: ep
        command: cmd
    steps:
      - name: s
        id: sid
        if: 'true'
        run: 'true'
        shell: bash
        working-directory: .
        env: {S: s}
        continue-on-error: false
        timeout-minutes: 5
        background: true
      - name: u
        id: uid
        if: 'true'
        uses: ./act
        with: {i: x, args: a, entrypoint: e}
        env: {S: s}
        continue-on-error: false
        timeout-minutes: 5
        background: false
      - wait: [sid]
        name: ww
        id: wid
      - wait-all: true
        name: wa
      - parallel:
          - {run: 'true', id: p1}
          - {uses: ./act, id: p2}
      - cancel: sid
        id: cid
''',
'short': '''
on: [push, workflow_dispatch]
permissions: read-all
concurrency: g
env: {A: a}
jobs:
  j1:
    runs-on: {group: gg, labels: [ubuntu-latest]}
    permissions: {}
    environment: e1
    concurrency: jg
    snapshot: im
    container: alpine
    services: {s1: alpine}
    steps: [{uses: 'actions/checkout@v5'}]
  j2:
    needs: j1
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{a: 1}]}}
    steps: [{run: 'true'}]
''',
'call': '''
on: push
jobs:
  c1:
    name: cn
    uses: ./.github/workflows/callee.yml
    with: {s: x, n: 1, b: true}
    secrets: {tok: a}
    if: 'true'
    permissions: {contents: read}
    concurrency: {group: g}
    cache-mode: read
    strategy: {fail-fast: true, max-parallel: 1, matrix: {q: [1, 2]}}
  c2:
    needs: [c1]
    uses: ./.github/workflows/callee.yml
    secrets: inherit
''',
'on': '''
on:
  push:
    branches: [main]
    tags: [v1]
    paths: [a]
  pull_request:
    types: [opened]
    branches-ignore: [x]
    paths-ignore: [b]
  pull_request_target: {types: [opened], branches: [x], paths: [a]}
  release: {types: [published]}
  issues: {types: opened}
  create:
  merge_group: {types: [checks_requested], branches: [a]}
  registry_package: {types: [published]}
  image_version: {types: [created], names: [a], versions: ['1.*']}
  schedule: [{cron: '1 2 * * *', timezone: UTC}]
  workflow_run: {workflows: [w1], types: [completed], branches: [main]}
  repository_dispatch: {types: [t1]}
  workflow_dispatch:
    inputs:
      s: {description: d, type: string, required: true, default: x}
      b: {type: boolean, default: true}
      n: {type: number, default: 1}
      c: {type: choice, options: [a, b], default: a}
      e: {type: environment}
  workflow_call:
    inputs:
      s: {description: d, type: string, required: true, default: x}
      b: {type: boolean, default: true}
      n: {type: number, default: 1}
    secrets:
      t: {description: d, required: true}
      u:
    outputs:
      o: {description: d, value: '${{ jobs.j.outputs.o }}'}
jobs:
  j: {runs-on: ubuntu-latest, steps: [{run: 'true'}]}
''',
}
ACTIONS = {
'acomp': '''
name: a
description: d
author: x
branding: {icon: box, color: blue}
inputs:
  i: {description: d, required: true, default: x, deprecationMessage: m}
  j: {}
outputs:
  o: {description: d, value: '${{ steps.r.outputs.x }}'}
runs:
  using: composite
  steps:
    - {name: n, id: r, if: 'true', run: 'true', shell: bash, env: {A: a}, continue-on-error: false, working-directory: .}
    - {name: n, id: u, if: 'true', uses: ./act, with: {a: b}, env: {A: a}, continue-on-error: false}
''',
'anode': '''
name: a
inputs:
  i: {default: x}
outputs:
  o: {description: d}
runs: {using: node20, main: m.js, pre: p.js, pre-if: 'true', post: q.js, post-if: 'true'}
''',
'adock': '''
name: a
inputs:
  i: {default: x}
outputs:
  o: {description: d}
runs: {using: docker, image: Dockerfile, entrypoint: e, args: [a, '${{ inputs.i }}'], env: {A: a}, pre-entrypoint: p, pre-if: 'true', post-entrypoint: q, post-if: 'true'}
''',
}
SEEDS.update(ACTIONS)

LIT = r'''~|NULLVAL|''|' '|" a "|true|True|'true'|yes|false|0|1|-1|1.5|100000000000|.inf|-.inf|.nan|1e3|0x10|0o17|007|1_0|5|'5'|abc|a b|2020-01-01|!!str 5|!!int 5|!!int 'a'|!foo a|!!null ''|!!bool true|"a\nb"|"\u0001"|"\u00e9"|"a\u00a0"|<<|=|
[]|[a]|['']|[~]|[' ']|[a, a]|[a, A]|[1, 2]|[true]|[[a]]|[[]]|[{a: b}]|[{}]|[a, {a: b}]|
{}|{a: b}|{a: ~}|{'': b}|{~: b}|{a: {b: c}}|{a: {}}|{a: [b]}|{a: []}|{a: b, A: c}|{1: 2}|{true: b}|{a: b, <<: {c: d}}|{? [a] : b}|{? {a: b} : c}'''.replace('\n', '').split('|')
EXPR = r'''github.ref|github|env.A|env|secrets.X|matrix.os|strategy.job-index|needs.n0.result|steps.sid.outputs.x|job.status|jobs.a.result|runner.os|inputs.x|vars.V|always()|always(1)|success()|success('a')|failure('a','b')|cancelled()|cancelled('a')|hashFiles('a')|hashFiles()|foo.bar|foo|foo()|insert|insert x|||'a'|''|'5'|'true'|true|True|5|null|1.5|'a' |'it''s'|('a')|'a' || 'b'|
github.ref == 'a}}b'|(github.ref|github.ref)|()|github..ref|github.ref.|.github|github['ref']|github["ref"]|github[ref]|github[0]|github[]|github.ref[|github.*|github.*.x|github[*]|!github.ref|!!github.ref|!|-1|+1|1 + 1|github.a = 1|github.a & 1|github.a && |&& github.a|github.a | 1|github.a, 1|github.ref-x|github.1x|github._x|github.-x|github.x y|github . ref|github .ref|format()|format('{0}')|format('{0}', github)|contains(1)|contains(1,2)|contains(1,2,3)|join()|join(github)|join(github, ',', 1)|toJSON()|toJSON(github, 1)|toJson(github)|fromJSON|fromJSON()|always|github()|GITHUB.REF|Always()|case(true,1)|case(true,1,2)|case(true,1,true,2)|startsWith('a')|endsWith('a','b')|'a' 'b'|[1]|{}|Infinity|-Infinity|NaN|Nan|TRUE|NULL|0x|0x1G|0xFF|0o7|0o8|1.|.5|1e|1e5|1e999|1_0|"a"|`a`|github.ref ? 1 : 2|github.ref; 1|github.ref # c|github.ref // c|\|a\b|é|github.é|1 == 1|1 == |1 === 1|1 <> 2|1 != 2|not true|true and true|github.ref>=1|github.ref => 1|format('{0}',,1)|format('a',)|format(,'a')|toJSON (github)|github.event.inputs|'a'.b|'a'[0]|1.a|true.a|null.a|fromJSON('{}').a|fromJSON('{}')['a'].*|(github).ref|(1)|((github.ref))'''.replace('\n', '')
# '||' inside expressions: split on single | only
import re
EXPR = [e.replace('\x00', '||') for e in EXPR.replace('||', '\x00').split('|')]
WRAP = ['a ${{ github.ref }}', '${{ github.ref }} b', '${{ github.ref }}${{ github.sha }}', '${{ github.ref', '${{ github.ref }', '${{github.ref}}', '$${{ github.ref }}', '${{ github.ref }}}}',
        '{{ github.ref }}', '$ {{ a }}', '${{ ${{ github.ref }} }}', 'a ${{ foo }} b', "a ${{ 'b' }} c", "${{ 'a' }}${{ 'b' }}", ' ${{ github.ref }} ', " ${{ 'a' }}", '${{ insert }} x', '}} ${{ github.ref }}', "${{ '${{ a }}' }}",
        '${{\tgithub.ref\t}}', '${{\ngithub.ref\n}}', '${{ github.ref\n}}\n', '${{\u00a0github.ref\u00a0}}', '${{ github.ref }}\n', 'x' * 30000]


def q(s):
    import json
    return json.dumps(s, ensure_ascii=False).replace('\x7f', '\\x7f')


COLL = [('[x]', 'seqexpr:' + e, lambda ind, e=e: '\n' + ind + '- ' + q('${{ ' + e + ' }}')) for e in ('github.ref', 'foo.bar', 'insert', "'a'", "''")]
MAPE = [('github.ref', q('a')), ('foo.bar', q('a')), ('insert', q('${{ github }}')), ('insert', '{a: b}'), ('insert', 'x'), ('insert', '~'), ('github.ref', q('${{ foo.bar }}')), ('github.ref', '{x: y}'), ('github.ref', '[x]'),
        ('github.ref', '~'), ("'a'", 'b'), ("''", 'b'), ('5', 'b'), ('secrets.x', 'b'), ('github.ref', q('${{ github.ref }}')), ('insert', q('${{ foo }}')), ('insert', '[a]')]


def values(ind):
    for v in LIT:
        yield v, ('' if v == 'NULLVAL' else v)
    for e in EXPR:
        yield '${{' + e + '}}', q('${{ ' + e + ' }}')
    for e in ('github.ref == 1', 'foo.bar', 'steps.sid.outcome', 'always()', 'success(1)', '!github.ref', "'a", 'a b', 'hashFiles(1)', 'secrets.x', 'env.A', '(', 'true && false', 'needs.n0.result', 'matrix.os', "a == ${{ 'b' }}"):
        yield 'bare ' + e, q(e)
    for w in WRAP:
        yield 'wrap ' + w[:40].replace('\n', '\\n'), q(w)
    for _, n, f in COLL:
        yield n, f(ind)
    for k, v in MAPE:
        yield 'map{%s}:%s' % (k, v), '\n' + ind + q('${{ ' + k + ' }}') + ': ' + v
        yield 'map+{%s}:%s' % (k, v), '\n' + ind + 'a: b\n' + ind + q('${{ ' + k + ' }}') + ': ' + v
    yield 'map a:foo', '\n' + ind + 'a: ' + q('${{ foo.bar }}')
    yield 'map a:ref', '\n' + ind + 'a: ' + q('${{ github.ref }}')
    yield 'map pre-${{ref}}', '\n' + ind + q('x-${{ github.ref }}') + ': a'


class N:  # node: kind s/m/l, text for scalars, items
    def __init__(s, kind, v): s.k, s.v = kind, v


def build(n, src):
    if isinstance(n, yaml.ScalarNode):
        t = src[n.start_mark.index:n.end_mark.index].strip()
        return N('s', t if '\n' not in t else q(n.value))
    if isinstance(n, yaml.SequenceNode):
        return N('l', [build(c, src) for c in n.value])
    return N('m', [[src[k.start_mark.index:k.end_mark.index], build(v, src)] for k, v in n.value])


def emit(n, ind=''):
    """text that follows 'key:' or '- '"""
    if n.k == 's':
        return ' ' + n.v if n.v and not n.v.startswith('\n') else n.v
    if not n.v:
        return ' {}' if n.k == 'm' else ' []'
    if n.k == 'm':
        return ''.join('\n' + ind + k + ':' + emit(v, ind + '  ') for k, v in n.v)
    return ''.join('\n' + ind + '-' + emit(v, ind + '  ') for v in n.v)


def text(root):
    return emit(root).lstrip('\n') + '\n'


KEYS = None


def allkeys():
    s = set()
    def walk(n):
        if n.k == 'm':
            for k, v in n.v:
                s.add(k); walk(v)
        elif n.k == 'l':
            for v in n.v: walk(v)
    for src in SEEDS.values():
        walk(build(yaml.compose(src), src))
    return sorted(k for k in s if k and k[0].islower())


def nodes(n, path=''):
    """yield (path, holder list, index, node, depth indent)"""
    if n.k == 'm':
        for i, (k, v) in enumerate(n.v):
            yield path + '/' + k, n.v[i], 1, v
            yield from nodes(v, path + '/' + k)
    elif n.k == 'l':
        for i, v in enumerate(n.v):
            yield path + '/%d' % i, n.v, i, v
            yield from nodes(v, path + '/%d' % i)


def maps(n, path=''):
    if n.k == 'm':
        yield path, n
        for k, v in n.v:
            yield from maps(v, path + '/' + k)
    elif n.k == 'l':
        for i, v in enumerate(n.v):
            yield from maps(v, path + '/%d' % i)


def gen(seed, vals=True, keys=True):
    src = SEEDS[seed]
    root = build(yaml.compose(src), src)
    yield seed + '||base', text(root)
    if vals:
        for path, h, i, v in list(nodes(root)):
            for name, val in values('                '):
                h[i] = N('s', val)
                yield seed + '|' + path + '|' + name, text(root)
            h[i] = v
    if keys:
        ks = allkeys()
        for path, m in list(maps(root)):
            orig = list(m.v)
            for i, (k, v) in enumerate(orig):
                for name, nk in (('UPPER', k.upper()), ('Title', k.title()), ('sp', q(k + ' ')), ('spl', q(' ' + k)), ('dq', q(k)), ('lit', q("${{ '" + k + "' }}")), ('nbsp', q(k + '\u00a0')), ('under', k.replace('-', '_')), ('plus', k + 'x')):
                    m.v = orig[:i] + [[nk, v]] + orig[i + 1:]
                    yield seed + '|' + path + '/' + k + '|ren ' + name, text(root)
                m.v = orig[:i] + orig[i + 1:]
                yield seed + '|' + path + '/' + k + '|del', text(root)
                for name, nk in (('same', k), ('UPPER', k.upper()), ('lit', q("${{ '" + k + "' }}")), ('expr', q('${{ github.ref }}'))):
                    m.v = orig + [[nk, v]]
                    yield seed + '|' + path + '/' + k + '|dup ' + name, text(root)
            have = {k for k, _ in orig}
            for k in ks + ['zz', "''", '~', '1', 'true', "' '", '<<', "'<<'", '? [a]\n', q('${{ github.ref }}'), q('${{ insert }}'), q('${{ foo }}'), q('a${{ github.ref }}'), q('${{ env.X }}'), 'x' * 1100]:
                if k not in have:
                    for val in (['~', 'abc'] if k in ks else ['abc', '{a: b}']):
                        m.v = orig + [[k, N('s', val)]]
                        yield seed + '|' + path + '|add ' + k[:30] + '=' + val, text(root)
            m.v = orig


if __name__ == '__main__':
    import sys
    for s in SEEDS:
        n = 0
        for _ in gen(s): n += 1
        print(s, n)
