import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
MAIN = "const e = process.env, p = require('path'); console.log('DIFF::' + (e.K || 'k') + '.v=' + [p.relative(e.GITHUB_WORKSPACE, __filename), e.INPUT_A, e.INPUT_B, Object.keys(e).filter(k => /^INPUT_/.test(k)).sort(), e.GITHUB_ACTION_PATH || '-', process.version.split('.')[0]].join('|').replaceAll(e.GITHUB_WORKSPACE, 'WS'))\n"
Y = "name: {n}\ndescription: d\ninputs: {{ a: {{ default: da }}, b: {{ required: true }} }}\n{x}runs: {{ using: {u}, main: {m} }}\n"
F, S = {}, []


def a(n, x='', u='node24', m='index.js', ext='yml', **kw):
    F[f'{n}/action.{ext}'] = Y.format(n=n, x=x, u=u, m=m)
    F[f'{n}/index.js'] = MAIN.replace("'DIFF::'", "'DIFF::'")


def use(i, path, w='', pre=''):
    S.append((i, (f'- run: |\n    {pre}\n' if pre else '') + f'- uses: {path}\n  id: {i}\n  continue-on-error: true\n  env: {{ K: {i} }}\n' + (f'  with: {w}\n' if w else '') + f'- run: echo "DIFF::{i}.o=${{{{ steps.{i}.outcome }}}}"\n'))


a('yaml', ext='yaml'); use('yaml', './yaml')
a('both'); F['both/action.yaml'] = Y.format(n='both', x='', u='node24', m='other.js'); F['both/other.js'] = "console.log('DIFF::both.v=yaml won')\n"; use('both', './both')
F['bothbad/action.yaml'] = F['yaml/action.yaml']; F['bothbad/index.js'] = MAIN; F['bothbad/action.yml'] = 'name: [broken\n'; use('bothbad', './bothbad')
F['caps/Action.yml'] = F['yaml/action.yaml']; F['caps/index.js'] = MAIN; use('caps', './caps')
a('sub/deep/er'); use('deep', './sub/deep/er'); use('deepslash', './sub/deep/er/'); use('dotdot', './sub/../sub/deep/./er'); use('dbl', './/sub//deep/er'); use('ymlfile', './sub/deep/er/action.yml')
for u in ('node12', 'node16', 'node20', 'node22', 'node24', 'node26', 'node25', 'node', 'nodejs', 'plugin', 'bash'):
    a('u-' + u, u=u); use('u-' + u, './u-' + u)
a('out', m='../lib/index.js'); F['lib/index.js'] = MAIN; use('out', './out')
a('outabs', m='/etc/hostname'); use('outabs', './outabs')
a('dotmain', m='./index.js'); use('dotmain', './dotmain'); a('mjs', m='index.mjs'); F['mjs/index.mjs'] = "import e from 'node:process'; console.log('DIFF::mjs.v=' + e.env.INPUT_A)\n"; use('mjs', './mjs')
a('ts', m='index.ts'); F['ts/index.ts'] = "const x: string = process.env.INPUT_A!; console.log('DIFF::ts.v=' + x)\n"; use('ts', './ts')
a('cts', m='index.cts'); F['cts/index.cts'] = "enum E { A = 3 }; console.log('DIFF::cts.v=' + E.A)\n"; use('cts', './cts')
a('noext', m='run'); F['noext/run'] = MAIN; use('noext', './noext')
a('json', m='x.json'); F['json/x.json'] = '{}'; use('json', './json')
a('esmtype'); F['esmtype/package.json'] = '{"type":"module"}'; use('esmtype', './esmtype')
a('esminside'); F['esminside/index.js'] = "import fs from 'fs'; import {a} from './a.js'; console.log('DIFF::esminside.v=' + a + typeof fs)\n"; F['esminside/a.js'] = 'export const a = 1\n'; use('esminside', './esminside')
a('nm'); F['nm/node_modules/tiny/index.js'] = 'module.exports = () => "vendored"\n'; F['nm/node_modules/tiny/package.json'] = '{"name":"tiny","version":"1.0.0"}'; F['nm/index.js'] = "console.log('DIFF::nm.v=' + require('tiny')())\n"; use('nm', './nm')
F['node_modules/roottiny/index.js'] = 'module.exports = 1\n'; a('nmroot'); F['nmroot/index.js'] = "console.log('DIFF::nmroot.v=' + require('roottiny'))\n"; use('nmroot', './nmroot')
a('nmmiss'); F['nmmiss/index.js'] = "require('@actions/core')\n"; use('nmmiss', './nmmiss')
a('link'); use('link', './linked'); use('linkmain', './linkmain'); F['linkmain/action.yml'] = Y.format(n='x', x='', u='node24', m='index.js'); use('linkyml', './linkyml'); F['linkyml/index.js'] = MAIN; use('linkout', './linkout'); use('linkloop', './linkloop')
use('unk', './unk'); a('unk', x='permissions: read\nfoo: { bar: 1 }\nauthor: me\nbranding: { icon: x, color: nope }\n')
a('unkruns'); F['unkruns/action.yml'] = F['unkruns/action.yml'].replace('main: index.js', 'main: index.js, zzz: 1'); use('unkruns', './unkruns')
a('unkin', x=''); F['unkin/action.yml'] = F['unkin/action.yml'].replace('{ required: true }', '{ required: true, type: boolean, options: [a, b], default: q }'); use('unkin', './unkin')
a('noname'); F['noname/action.yml'] = 'runs: { using: node24, main: index.js }\n'; use('noname', './noname', '{ a: x }')
F['noruns/action.yml'] = 'name: x\ndescription: y\n'; use('noruns', './noruns')
F['nomain/action.yml'] = 'name: x\nruns: { using: node24 }\n'; use('nomain', './nomain')
F['nousing/action.yml'] = 'name: x\nruns: { main: index.js }\n'; F['nousing/index.js'] = MAIN; use('nousing', './nousing')
F['empty/action.yml'] = ''; use('empty', './empty')
F['emptydir/readme'] = 'x'; use('emptydir', './emptydir'); use('missing', './missing')
F['tab/action.yml'] = 'name: x\nruns:\n\tusing: node24\n'; use('tab', './tab')
F['dupkey/action.yml'] = 'name: x\nname: y\nruns: { using: node24, main: index.js }\n'; F['dupkey/index.js'] = MAIN; use('dupkey', './dupkey')
F['dupinput/action.yml'] = 'name: x\ninputs: { a: { default: 1 }, A: { default: 2 } }\nruns: { using: node24, main: index.js }\n'; F['dupinput/index.js'] = MAIN; use('dupinput', './dupinput')
F['odd/action.yml'] = '''name: x
inputs:
  a: { default: da }
  b: ~
  "with space": { default: 1 }
  dash-ed: { default: 2 }
  dot.ted: { default: 3 }
  under_score: { default: 4 }
  UPPER: { default: 5 }
  "ünï": { default: 6 }
  "a=b": { default: 7 }
  "tab\\there": { default: 8 }
  "123": { default: 9 }
  "*": { default: 10 }
  "$x": { default: 11 }
runs: { using: node24, main: index.js }
'''
F['odd/index.js'] = "const e = process.env; console.log('DIFF::' + e.K + '.v=' + JSON.stringify(Object.keys(e).filter(k => /^INPUT_/.test(k)).sort().map(k => k + ':' + e[k])))\n"
use('odd', './odd'); use('odd2', './odd', '{ "WITH SPACE": w, Dash-ed: "x\\n", "dot.ted": "", upper: ~, "ÜNÏ": z, new one: n }')
F['len/action.yml'] = 'name: x\ninputs: { a: {}, b: {} }\nruns: { using: node24, main: index.js }\n'; F['len/index.js'] = "const e = process.env; console.log('DIFF::' + e.K + '.v=' + [e.INPUT_A?.length, JSON.stringify(e.INPUT_A?.slice(-4)), e.INPUT_B?.length])\n"
use('trail', './len', '{ a: "x\\n\\n", b: "${{ \'\' }}\\n" }'); S.append(('mk', '- id: mk\n  run: |\n    echo "big=$(head -c 100000 /dev/zero | tr "\\0" a)" >> $GITHUB_OUTPUT\n    { echo "ml<<E"; printf "a\\n\\n\\n"; echo E; } >> $GITHUB_OUTPUT\n'))
use('huge', './len', '{ a: "${{ steps.mk.outputs.big }}", b: "${{ steps.mk.outputs.ml }}" }')
use('huge2', './len', '{ a: "${{ steps.mk.outputs.big }}${{ steps.mk.outputs.big }}" }')
use('gen', './gen', pre="mkdir gen && cp yaml/action.yaml yaml/index.js gen/"); use('gen2', './gen', pre="sed -i 's/default. da/default: changed/' gen/action.yaml && cat gen/action.yaml"); use('gen3', './gen', pre='cp bothbad/action.yml gen/action.yml'); use('gen4', './gen', pre="echo 'console.log(\"DIFF::gen4.v=new code\")' > gen/index.js; cp yaml/action.yaml gen/action.yml")
use('igngen', './build/act', pre='mkdir -p build/act && cp yaml/action.yaml yaml/index.js build/act/')
F['.gitignore'] = 'build/\n'
# defaults
F['defs/action.yml'] = '''name: x
inputs:
  a: { default: "${{ github.event_name }}-${{ runner.os }}-${{ job.status }}-${{ strategy.job-index }}-${{ matrix.x }}" }
  b: { default: "${{ github.action }}|${{ github.action_path }}" }
runs: { using: node24, main: index.js }
'''
F['defs/index.js'] = MAIN; use('defs', './defs')
F['defbad/action.yml'] = 'name: x\ninputs: { a: { default: "${{ secrets.X }}" }, b: { default: "${{ needs.x.result }}" } }\nruns: { using: node24, main: index.js }\n'; F['defbad/index.js'] = MAIN; use('defbad', './defbad'); use('defbad2', './defbad', '{ a: 1, b: 2 }')
F['deferr/action.yml'] = 'name: x\ninputs: { a: { default: "${{ fromJSON(github.ref) }}" } }\nruns: { using: node24, main: index.js }\n'; F['deferr/index.js'] = MAIN; use('deferr', './deferr'); use('deferr2', './deferr', '{ a: given }')
F['defseq/action.yml'] = 'name: x\ninputs: { a: { default: [1, 2] } }\nruns: { using: node24, main: index.js }\n'; F['defseq/index.js'] = MAIN; use('defseq', './defseq')
F['inseq/action.yml'] = 'name: x\ninputs: [a, b]\nruns: { using: node24, main: index.js }\n'; F['inseq/index.js'] = MAIN; use('inseq', './inseq')
F['inscalar/action.yml'] = 'name: x\ninputs: { a: text }\nruns: { using: node24, main: index.js }\n'; F['inscalar/index.js'] = MAIN; use('inscalar', './inscalar')
F['outs/action.yml'] = 'name: x\noutputs: { a: { value: x }, b: text }\nruns: { using: node24, main: index.js }\n'; F['outs/index.js'] = MAIN; use('outs', './outs')
F['bom/action.yml'] = '\ufeff' + F['yaml/action.yaml']; F['bom/index.js'] = '\ufeff#!/usr/bin/env node\n' + MAIN; use('bom', './bom')
F['crlf/action.yml'] = F['yaml/action.yaml'].replace('\n', '\r\n'); F['crlf/index.js'] = MAIN; use('crlf', './crlf')
F['.gitattributes'] = '* -text\n'
n = 26
J = {}
co = '- uses: actions/checkout@v5\n'
seqd = {'gen', 'gen2', 'gen3', 'gen4', 'mk', 'trail', 'huge', 'huge2'}
A = [s for s in S if s[0] not in seqd]
for i in range(0, len(A), n):
    J[f'j{i // n}'] = 'steps:\n' + '\n'.join('  ' + l for l in (co + ''.join(t for _, t in A[i:i + n])).strip().split('\n'))
J['seq'] = 'steps:\n' + '\n'.join('  ' + l for l in (co + ''.join(t for k, t in S if k in seqd)).strip().split('\n'))
F['.github/workflows/ci.yml'] = wf('ci', J)
if __name__ == '__main__':
    write('mp-meta3', F, {'lci_args': ['--isolate'], 'symlinks': {'linked': 'link', 'linkmain/index.js': '../yaml/index.js', 'linkyml/action.yml': '../yaml/action.yaml', 'linkout': '../../../../../../../../tmp/mp-none', 'linkloop': 'linkloop'}})
