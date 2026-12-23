#!/usr/bin/env python3
"""Random deep nesting of local and repository actions: ni_nest_gen.py <seed> <fixture> [jobs] [remote share] [error share]

Composite actions call composite, node and docker actions with random if:, continue-on-error:, env:, ids (the same ids
at each level), inputs and failures. Every run step prints a DIFF:: marker with its contexts (steps, inputs, env, job.status).
"""
import json, os, random, shutil, sys
seed, fx = int(sys.argv[1]), sys.argv[2]
NJ = int(sys.argv[3]) if len(sys.argv) > 3 else 6
REM = float(sys.argv[4]) if len(sys.argv) > 4 else 0
ERR = float(sys.argv[5]) if len(sys.argv) > 5 else 0
CONT = len(sys.argv) > 6  # any 6th argument: jobs run in a container
R = random.Random(seed)
B = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures', fx) + '/'
assert fx.startswith('ni-')
shutil.rmtree(B, ignore_errors=True)
def w(p, t):
    q = B + p; os.makedirs(os.path.dirname(q), exist_ok=True); open(q, 'w').write(t)
IFS = [None]*7 + ['always()', 'failure()', '!cancelled()', 'success() || failure()', "inputs.m == 'a'", "inputs.m != 'a' && always()",
       "steps.a.outcome == 'failure' && always()", "env.E1 == 'x'", "failure() && steps.b.conclusion == 'failure'", "contains(env.TRAIL, '3')",
       "always() && job.status == 'success'", "steps.a.outputs.o != '' && !failure()", 'true', "${{ failure() }}", "hashFiles('nofile') == ''", "github.action_status == 'failure' && always()"]
COE = [None]*8 + ['true', 'false', "${{ inputs.m == 'b' }}", "${{ steps.a.outcome == 'success' }}", "${{ env.E1 == 'x' }}", "${{ failure() }}"][:5]
XV = ['${{ inputs.x }}+', 'lit', '${{ steps.a.outputs.o }}', "${{ env.E1 }}-", '${{ job.status }}', '${{ inputs.nope }}', "${{ toJSON(steps.b.outputs) }}", '${{ github.action }}']
OV = ['${{ inputs.x }}', "${{ steps.a.outcome == 'success' && steps.a.outputs.o || 'none' }}", '${{ job.status }}', "${{ toJSON(steps.b) != 'null' }}", 'lit', '${{ steps.c.outputs.r }}', '${{ env.TRAIL }}']
cnt = [0]
def q(s): return json.dumps(s)
BAD = '${{ fromJSON(steps.a.outputs.o) }}'
def bad(v): return BAD if R.random() < ERR else v
def run_step(path, i, sid, top, ind):
    k = f'{path}.{i}'
    fail = R.random() < .2
    L = [f'- name: r{k}']
    if sid: L.append(f'  id: {sid}')
    c = R.choice(IFS)
    if top and c: c = c.replace('inputs.m', 'env.M')
    c = 'fromJSON(steps.a.outputs.o)' if R.random() < ERR else c
    if c: L.append(f'  if: {q(c)}')
    c = bad(R.choice(COE))
    if top and c: c = c.replace('inputs.m', 'env.M')
    if c: L.append(f'  continue-on-error: {c if c in ("true","false") else q(c)}')
    if not top: L.append('  shell: bash')
    L += ['  env:', '    S: ${{ toJSON(steps) }}', '    I: ${{ toJSON(inputs) }}', '    J: "${{ job.status }}|${{ github.action_status }}|${{ github.action }}"']
    if R.random() < .3: L.append(f'    E1: {q(R.choice(["x", "y", "${{ env.E1 }}z", "${{ inputs.x }}"]))}')
    if R.random() < ERR: L.append('    BADV: ' + q(BAD))
    if R.random() < ERR and not top: L.append('  working-directory: ' + q(BAD))
    body = [f'''echo "DIFF::{k}=$(jq -Sc 'map_values([.outputs,.outcome,.conclusion])' <<<"$S")|$(jq -Sc . <<<"$I")|$J|$GITHUB_ACTION|${{E1-unset}}|${{E2-unset}}|$TRAIL|$(basename "${{GITHUB_ACTION_PATH:-none}}")"''',
            f'echo "o={k.split(".")[-1]}{R.choice(["", "${{ inputs.x }}"])}" >> $GITHUB_OUTPUT']
    if R.random() < .4: body.append(f'echo "TRAIL=${{TRAIL}}{R.randint(0,9)}" >> $GITHUB_ENV')
    if R.random() < .15: body.append(f'echo "E1={R.choice("xyz")}" >> $GITHUB_ENV')
    if fail: body.append(f'exit {R.randint(1, 9)}')
    L += ['  run: |'] + ['    ' + b for b in body]
    return [ind + l for l in L]
def use_step(path, i, sid, top, ind, depth):
    k = f'{path}.{i}'
    kind = R.choices(['comp', 'node', 'dock', 'npre', 'npif'], [6 if depth < 6 else 0, 2, .4, 1 if REM else 0, 1])[0]
    if kind == 'comp': tgt = comp(k, depth + 1)
    else: tgt = kind
    ref = f'sankalphs/lci-difftest/.github/actions/{tgt}@fx/{fx}' if R.random() < REM and kind != 'dock' else f'./.github/actions/{tgt}'
    L = [f'- uses: {ref}']
    if R.random() < .5: L.append(f'  name: u{k}')
    if sid: L.append(f'  id: {sid}')
    c = R.choice(IFS)
    if top and c: c = c.replace('inputs.m', 'env.M')
    c = 'fromJSON(steps.a.outputs.o)' if R.random() < ERR else c
    if c: L.append(f'  if: {q(c)}')
    c = bad(R.choice(COE))
    if top and c: c = c.replace('inputs.m', 'env.M')
    if c: L.append(f'  continue-on-error: {c if c in ("true","false") else q(c)}')
    if R.random() < .35: L += ['  env:', f'    {R.choice(["E1", "E2"])}: {q(R.choice(["x", "y", "${{ env.E1 }}w"]))}']
    L += ['  with:', f'    x: {q(bad(R.choice(XV)))}']
    if R.random() < .7: L.append(f'    m: {q(R.choice(["a", "b", "${{ inputs.m }}"]) if not top else R.choice("ab"))}')
    if kind != 'comp': L += [f'    k: {k}', f'    f: {q("1" if R.random() < .15 else "0")}', f'    pf: {q("1" if R.random() < .07 else "0")}']
    return [ind + l for l in L]
def ids(n):
    a = ['a', 'b', 'c', 'd', 'e', 'f', 'g'][:n]
    return [x if R.random() < .75 else None for x in a]
def steps(path, depth, top, ind):
    n = R.randint(2, 4); out = []
    for i, sid in enumerate(ids(n)):
        if R.random() < (.55 if depth < 5 else .25): out += use_step(path, i, sid, top, ind, depth)
        else: out += run_step(path, i, sid, top, ind)
    out += run_step(path, 9, None, top, ind)
    return out
def comp(path, depth):
    cnt[0] += 1; name = f'c{cnt[0]}'
    st = steps(path, depth, False, '    ')
    w(f'.github/actions/{name}/action.yml', f'''name: {name}
description: d
inputs:
  x: {{description: d, default: 'd{cnt[0]}'}}
  m: {{description: d, default: {R.choice('ab')}}}
outputs:
  o: {{description: d, value: '${{{{ steps.a.outputs.o }}}}/${{{{ steps.b.outputs.o }}}}'}}
  s: {{description: d, value: '${{{{ steps.b.outcome }}}}'}}
  r: {{description: d, value: {q(bad(R.choice(OV)))}}}
runs:
  using: composite
  steps:
''' + '\n'.join(st) + '\n')
    return name
jobs = []
for j in range(NJ):
    st = ['      - uses: actions/checkout@v4']
    if CONT: st += ['      - run: install -m 755 .github/jq.js /usr/local/bin/jq']
    for i, sid in enumerate(['a', 'b', 'c']):
        st += use_step(f'j{j}', i, sid, True, '      ', 1) if R.random() < .75 else run_step(f'j{j}', i, sid, True, '      ')
    r = run_step(f'j{j}', 9, None, True, '      ')
    r = [l for l in r if not l.strip().startswith(('if:', 'continue-on'))]; r.insert(1, '        if: always()'); st += r
    jobs.append(f'  j{j}:\n    runs-on: ubuntu-latest\n{"    container: node:20-bookworm" + chr(10) if CONT else ""}    env: {{M: {R.choice("ab")}, TRAIL: t}}\n    steps:\n' + '\n'.join(st))
w('.github/workflows/w.yml', f'name: {fx}\non: push\njobs:\n' + '\n'.join(jobs) + '\n')
IN = 'inputs: {x: {description: d, default: nx}, m: {description: d}, k: {description: d}, f: {description: d}, pf: {description: d}}\n'
w('.github/actions/node/action.yml', 'name: node\ndescription: d\n' + IN + 'outputs: {o: {description: d}}\nruns: {using: node20, main: m.js, post: p.js}\n')
w('.github/actions/npre/action.yml', 'name: npre\ndescription: d\n' + IN + 'outputs: {o: {description: d}}\nruns: {using: node20, pre: pre.js, main: ../node/m.js, post: ../node/p.js}\n')
w('.github/actions/npre/pre.js', '''const p=process.env,ln=s=>s.replace(/\\s+/g,'_');
console.log(`DIFF::${p.INPUT_K||'none'}.pre=${ln(p.INPUT_X)}|${p.INPUT_M}|${p.GITHUB_ACTION}|${p.E1}|${p.E2}|${p.TRAIL}`);
require('fs').appendFileSync(p.GITHUB_STATE,'k=P'+p.INPUT_K+'\\n');
''')
w('.github/actions/npif/action.yml', 'name: npif\ndescription: d\n' + IN + 'outputs: {o: {description: d}}\nruns: {using: node20, main: ../node/m.js, post: ../node/p.js, post-if: "' + R.choice(['failure()', 'success()', "steps.a.outcome == 'success'", 'job.status == \'failure\'', "inputs.m == 'a'"]) + '"}\n')
w('.github/actions/node/m.js', '''const fs=require('fs'),p=process.env,ln=s=>s.replace(/\\s+/g,'_');
console.log(`DIFF::${p.INPUT_K}.n=${ln(p.INPUT_X)}|${p.INPUT_M}|${p.GITHUB_ACTION}|${p.E1}|${p.E2}|${p.TRAIL}`);
fs.appendFileSync(p.GITHUB_OUTPUT,'o=n'+ln(p.INPUT_X)+'\\n');fs.appendFileSync(p.GITHUB_STATE,'k='+p.INPUT_K+'\\n');
fs.appendFileSync(p.GITHUB_ENV,`TRAIL=${p.TRAIL}n\\n`);
if(p.INPUT_F==='1')process.exit(3);
''')
w('.github/actions/node/p.js', '''const fs=require('fs'),p=process.env,ln=s=>s.replace(/\\s+/g,'_'),f=p.RUNNER_TEMP+'/order.txt';
fs.appendFileSync(f,'x');
console.log(`DIFF::post.${p.STATE_k}=${fs.readFileSync(f,'utf8').length}|${ln(p.INPUT_X)}|${p.INPUT_M}|${p.INPUT_K}|${p.GITHUB_ACTION}|${p.E1}|${p.E2}|${p.TRAIL}`);
if(p.INPUT_PF==='1')process.exit(4);
''')
w('.github/actions/dock/action.yml', 'name: dock\ndescription: d\n' + IN + 'outputs: {o: {description: d}}\nruns: {using: docker, image: Dockerfile, args: ["${{ inputs.k }}", "${{ inputs.x }}"]}\n')
w('.github/actions/dock/Dockerfile', 'FROM alpine:3.20\nCOPY e.sh /e.sh\nENTRYPOINT ["sh", "/e.sh"]\n')
w('.github/actions/dock/e.sh', '''x=$(echo "$2" | tr -s ' \\n' '__')
echo "DIFF::$1.d=$x|$INPUT_M|$GITHUB_ACTION|$E1|$E2|$TRAIL"
echo "o=d$x" >> $GITHUB_OUTPUT
echo "TRAIL=${TRAIL}d" >> $GITHUB_ENV
[ "$INPUT_F" = 1 ] && exit 5
exit 0
''')
if CONT: w('.github/jq.js', '''#!/usr/bin/env node
const srt=v=>Array.isArray(v)?v.map(srt):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,srt(v[k])])):v;
let d=srt(JSON.parse(require('fs').readFileSync(0,'utf8')));
if(process.argv[3]!=='.')d=Object.fromEntries(Object.entries(d).map(([k,v])=>[k,[v.outputs,v.outcome,v.conclusion]]));
console.log(JSON.stringify(d));
''')
if REM: w('.lci.yml', 'remote_actions: true\n')
print(fx, cnt[0], 'composites')
