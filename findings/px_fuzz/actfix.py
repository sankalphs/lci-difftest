"""Write a fixture that asks GitHub (and lci) which local action.yml files load: one step per case, outcome printed as DIFF::<id>.
Usage: actfix.py <fixture> <cases.json: {id: {note, files|text}}>"""
import json, os, sys, shutil
fx, cases = sys.argv[1], json.load(open(sys.argv[2]))
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fixtures', fx)
shutil.rmtree(R, ignore_errors=True); os.makedirs(R + '/.github/workflows'); os.makedirs(R + '/act')
open(R + '/act/action.yml', 'w').write("inputs: {a: {default: x}}\nruns: {using: composite, steps: [{run: 'true', shell: bash}]}\n")
ids = list(cases); w = ['on: push', 'jobs:']
for g in range(0, len(ids), 80):
    w += [f'  g{g // 80}:', '    runs-on: ubuntu-latest', '    steps:', '      - uses: actions/checkout@v5']
    for i in ids[g:g + 80]:
        d = f'{R}/a/{i}'; os.makedirs(d)
        open(d + '/action.yml', 'wb').write(cases[i]['text'].encode())
        for n, t in cases[i].get('files', {}).items(): open(f'{d}/{n}', 'w').write(t)
        w += [f'      - {{id: {i}, uses: ./a/{i}, continue-on-error: true}}']
    w += ['      - if: always()', '        run: |'] + [f'          echo "DIFF::{i}=${{{{ steps.{i}.outcome }}}} o=${{{{ steps.{i}.outputs.o }}}}"' for i in ids[g:g + 80]]
open(R + '/.github/workflows/w.yml', 'w').write('\n'.join(w) + '\n')
json.dump({i: cases[i]['note'] for i in ids}, open(R + '/cases.json', 'w'), indent=0)
print(fx, len(ids))
