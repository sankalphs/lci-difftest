"""Write a fixture with one small workflow file per case. Usage: wffix.py <fixture> <cases.json: {id: {note, text}}>. Prints lci/oracle verdicts."""
import json, os, sys, shutil
from pxlib import *
fx, cases = sys.argv[1], json.load(open(sys.argv[2]))
R = os.path.join(HERE, '..', '..', 'fixtures', fx)
shutil.rmtree(R, ignore_errors=True); os.makedirs(R + '/.github/workflows'); os.makedirs(R + '/act')
open(R + '/act/action.yml', 'w').write("inputs: {a: {default: x}}\nruns: {using: composite, steps: [{run: 'echo \"DIFF::act=${{ inputs.a }}\"', shell: bash}]}\n")
shutil.copy(PX + '/root/.github/workflows/callee.yml', R + '/.github/workflows/callee.yml')
T = {k: v['text'] for k, v in cases.items()}
L, O = lci(T), oracle(T); N = {}
for k in cases:
    open(f'{R}/.github/workflows/{k}.yml', 'wb').write(T[k].encode())
    N[k] = f"{cases[k]['note']} | L={L[k]['ok']} O={O[k]['ok']} {(L[k].get('msg') or O[k].get('msg') or '')[:110]}"
    print(k, N[k])
json.dump(N, open(R + '/cases.json', 'w'), indent=0)
print(len(N), 'files')
