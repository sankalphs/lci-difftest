#!/usr/bin/env python3
"""PS batch 2: keys that lci takes out of the file before the check."""
import os, shutil
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = f'{R}/fixtures/ps-load2/.github/workflows'
shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
OK = "    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n"
def job(n, extra='', on='on: push\n', top='', body=OK): open(f'{d}/{n}.yml', 'w').write(on + top + 'jobs:\n  j:\n' + ''.join('    ' + l + '\n' for l in extra.splitlines()) + body)
for n, e in {'nosuch':'nosuch.x','secrets':"secrets.X == ''",'env':"env.X == ''",'syntax':'1 +','litstr':"'abc'",'refname':'github.ref_name','null':'null','matrix':'matrix.v == 1','func':"hashFiles('x') == ''"}.items():
    job('dep-' + n, 'environment:\n  name: ps-env\n  deployment: ${{ ' + e + ' }}')
for n, e in {'nosuch':'nosuch.x','syntax':'1 +','runner':'runner.os','ok':'github.ref_name'}.items():
    job('svc-' + n, 'if: false\nservices:\n  db:\n    image: redis\n    entrypoint: ${{ ' + e + ' }}')
for n, e in {'nosuch':'nosuch.x','litbad':"'bad'",'runbad':'github.ref_name','litup':"'MAX'",'secrets':'secrets.X','num':'5'}.items():
    job('q-' + n, 'concurrency:\n  group: ps-' + n + '\n  queue: ${{ ' + e + ' }}')
job('qw-nosuch', top='concurrency:\n  group: ps-w1\n  queue: ${{ nosuch.x }}\n'); job('qw-secrets', top='concurrency:\n  group: ps-w2\n  queue: ${{ needs.x }}\n'); job('qw-cip', top="concurrency:\n  group: ps-w3\n  queue: max\n  cancel-in-progress: ${{ github.ref != 'x' }}\n")
job('cm-lit', "cache-mode: ${{ 'read' }}"); job('cm-expr', "cache-mode: ${{ github.ref == 'x' && 'write' || 'read' }}"); job('cm-up', "cache-mode: READ"); job('cm-top', top="cache-mode: ${{ 'read' }}\n")
for n, s in {'1x':'version: 1.x','01':'version: "01.*"','star':'version: "*"','num':'version: 1','expr':'version: "${{ nosuch.x }}"'}.items(): job('snap-v' + n, 'snapshot: {image-name: img, ' + s + '}')
for n, s in {'secrets':"secrets.X == ''",'syntax':'a ==','env':"env.X == ''",'hash':"hashFiles('x') == ''"}.items(): job('snap-if' + n, 'snapshot: {image-name: img, if: "' + s + '"}')
job('snap-nameexpr', 'snapshot: "${{ nosuch.x }}"')
for n in 'q-num qw-secrets cm-up snap-ifhash dep-null'.split(): os.remove(f'{d}/{n}.yml')
print(len(os.listdir(d)))
