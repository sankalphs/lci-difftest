"""XW: step-level differential fuzz (status propagation, outcome/conclusion, post steps).

  python findings/xw_gen.py <fixture> <seed> <nfiles> <jobs_per_file> [hand]

One workflow file holds several jobs; each job is one random case (runs-on: ubuntu-latest).
Every job: s0 = actions/checkout@v4, s1 = setup run step, then 4-10 random steps, then `end`
(if: always()). Markers:
  DIFF::<case>.<step>=ran|<job.status>|<toJSON(steps) compact>      run steps
  DIFF::<case>.<step>=ran|<job.status>|<toJSON(steps)>              node actions (main)
  DIFF::<case>.<step>.post=post|<job.status>|<post sequence>        node action posts
  DIFF::<case>.<step>.i<k>=ran|<job.status>|<toJSON(steps)>         composite inner steps
  DIFF::<case>.end=<job.status>|<toJSON(steps)>
Writes fixtures/<fixture>/xw-meta.json: case -> list of (step id, kind).
"""
import json, os, random, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MAIN_JS = r'''const fs = require('fs');
const e = process.env;
const tag = e.INPUT_TAG;
let s = e.INPUT_STEPS || '';
try { s = JSON.stringify(JSON.parse(s)); } catch (x) { s = 'BAD:' + s.replace(/\s+/g, ''); }
console.log(`DIFF::${tag}=ran|${e.INPUT_STATUS}|${s}`);
fs.appendFileSync(e.GITHUB_OUTPUT, `v=${tag.replace(/\./g, '_')}\n`);
if (e.INPUT_FAIL === 'true') { console.log('::error::main fail ' + tag); process.exitCode = 1; }
'''

POST_JS = r'''const fs = require('fs'), path = require('path');
const e = process.env;
const tag = e.INPUT_TAG;
const f = path.join(e.RUNNER_TEMP, 'xw-seq-' + e.GITHUB_JOB);
fs.appendFileSync(f, tag + ',');
console.log(`DIFF::${tag}.post=post|${e.INPUT_STATUS}|${fs.readFileSync(f, 'utf8')}`);
if (e.INPUT_POSTFAIL === 'true') { console.log('::error::post fail ' + tag); process.exitCode = 1; }
'''

PRE_JS = r'''console.log(`DIFF::${process.env.INPUT_TAG}.pre=pre`);
'''

# name -> post-if (None = default)
NODE = {
    'n-def': None,
    'n-alw': 'always()',
    'n-fail': 'failure()',
    'n-succ': 'success()',
    'n-lin': "runner.os == 'Linux'",
    'n-js': "job.status == 'failure'",
    'n-pre': 'always()',
}


def node_yml(name, postif):
    lines = [f'name: {name}', 'inputs:', '  tag: {required: true}', "  fail: {default: 'false'}",
             "  postfail: {default: 'false'}", "  status: {default: ''}", "  steps: {default: ''}",
             'outputs:', '  v: {description: v}', 'runs:', '  using: node20', '  main: main.js', '  post: post.js']
    if name == 'n-pre':
        lines += ['  pre: pre.js', "  pre-if: always()"]
    if postif:
        lines.append(f'  post-if: "{postif}"')
    return '\n'.join(lines) + '\n'


COMPACT = "$(printf '%s' \"$S\" | tr -d ' \\n\\r')"

STEP_IFS = [
    None, None, None, 'always()', 'success()', 'failure()', 'cancelled()', '!cancelled()',
    "steps.{p}.outcome == 'failure'", "steps.{p}.conclusion == 'success'", "job.status == 'failure'",
    "job.status == 'success'", "failure() && steps.{p}.outcome == 'failure'",
    "always() && steps.{p}.conclusion == 'failure'", "!cancelled() && job.status == 'failure'",
    "success() || steps.{p}.outcome == 'failure'", "failure() || job.status == 'success'",
    "steps.{p}.outcome != 'skipped'", "always() && steps.{p}.outcome == 'skipped'",
    "${{{{ failure() }}}}", "always() && steps.{p}.outputs.v != ''",
]
COES = ['true', '${{{{ true }}}}', "${{{{ steps.{p}.outcome == 'failure' }}}}", "${{{{ job.status == 'success' }}}}",
        "${{{{ fromJSON('true') }}}}", '${{{{ false }}}}', "${{{{ steps.{p}.conclusion == 'success' }}}}"]
INNER_IFS = [None, None, 'always()', 'failure()', 'success()', "steps.{p}.outcome == 'failure'",
             "job.status == 'failure'", '!cancelled()', "always() && job.status == 'success'",
             "steps.{p}.conclusion == 'success'", "failure() || steps.{p}.outcome == 'failure'"]


def q(s):
    """YAML single-quoted scalar."""
    return "'" + s.replace("'", "''") + "'"


def run_lines(marker_key, fail, ind='      '):
    body = f'echo "DIFF::{marker_key}=ran|$JS|{COMPACT}"'
    if fail:
        body += '\nexit 1'
    out = [f'{ind}shell: bash', f'{ind}env:', f'{ind}  JS: ${{{{ job.status }}}}', f'{ind}  S: ${{{{ toJSON(steps) }}}}',
           f'{ind}run: |']
    out += [f'{ind}  {x}' for x in body.split('\n')]
    return out


MODE = int(os.environ.get('XW_MODE', '1'))


def gen_composite(rnd, name, idx=0):
    n = rnd.randint(2, 4) if MODE == 1 else rnd.randint(3, 6)
    lines = [f'name: {name}', 'inputs:', '  tag: {required: true}', 'outputs:',
             '  o: {description: o, value: "${{ steps.i0.outputs.v }}"}',
             f'  last: {{description: l, value: "${{{{ steps.i{n - 1}.outcome }}}}"}}',
             'runs:', '  using: composite', '  steps:']
    desc = []
    for k in range(n):
        lines.append(f'    - id: i{k}')
        if k:
            c = rnd.choice(INNER_IFS)
            if c:
                c = c.format(p=f'i{rnd.randrange(k)}')
                lines.append(f'      if: {q(c)}' if not c.startswith('${{') else f'      if: {c}')
        kind = rnd.choice(['pass', 'pass', 'fail', 'coe', 'node']) if k else 'pass'
        if MODE == 2 and k and idx and rnd.random() < 0.3:
            kind = 'comp'
        if kind == 'comp':
            if rnd.random() < 0.4:
                lines.append(f"      continue-on-error: {rnd.choice(['true', '${{ true }}'])}")
            lines += [f'      uses: ./.github/actions/c{rnd.randrange(idx)}', '      with:',
                      f'        tag: ${{{{ inputs.tag }}}}.i{k}']
        elif kind == 'node':
            act = 'n-alw' if MODE == 1 else rnd.choice(['n-def', 'n-alw', 'n-fail', 'n-succ', 'n-js'])
            fail = MODE == 2 and rnd.random() < 0.35
            if fail and rnd.random() < 0.5:
                lines.append('      continue-on-error: true')
            lines += [f'      uses: ./.github/actions/{act}', '      with:',
                      f'        tag: ${{{{ inputs.tag }}}}.i{k}', "        status: ${{ job.status }}",
                      "        steps: ${{ toJSON(steps) }}", f"        fail: '{str(fail).lower()}'"]
            if MODE == 2 and rnd.random() < 0.15:
                lines.append("        postfail: 'true'")
            kind = 'node:' + act
        else:
            if kind == 'coe':
                lines.append('      continue-on-error: true')
            body = [f'echo "DIFF::${{{{ inputs.tag }}}}.i{k}=ran|$JS|{COMPACT}"', 'echo "v=x" >> "$GITHUB_OUTPUT"']
            if kind in ('fail', 'coe'):
                body.append('exit 1')
            lines += ['      shell: bash', '      env:', '        JS: ${{ job.status }}',
                      '        S: ${{ toJSON(steps) }}', '      run: |'] + ['        ' + b for b in body]
        desc.append(kind)
    return '\n'.join(lines) + '\n', desc


def gen_job(rnd, case, ncomp):
    n = rnd.randint(4, 10)
    head = [f'  {case}:', '    runs-on: ubuntu-latest']
    if MODE == 2 and rnd.random() < 0.2:
        head.append('    continue-on-error: true')
    lines = head + ['    steps:',
             '      - name: s0', '        id: s0', '        uses: actions/checkout@v4',
             '      - name: s1', '        id: s1'] + run_lines(f'{case}.s1', False, '        ')[:-2] + [
             '        run: |', '          mkdir -p xwc && echo x > xwc/f',
             f'          echo "DIFF::{case}.s1=ran|$JS|{COMPACT}"']
    kinds = [('s0', 'checkout'), ('s1', 'run')]
    for i in range(2, n + 2):
        sid = f's{i}'
        prev = rnd.choice([k for k, _ in kinds])
        kind = rnd.choices(['pass', 'fail', 'coe', 'comp', 'node', 'checkout', 'cache'],
                           [4, 3, 3, 3, 4, 1, 1] if MODE == 1 else [3, 2, 2, 6, 4, 0, 1])[0]
        st = [f'      - name: {sid}', f'        id: {sid}']
        c = rnd.choice(STEP_IFS)
        if c:
            c = c.format(p=prev)
            st.append(f'        if: {q(c)}' if not c.startswith('${{') else f'        if: {c}')
        if kind in ('pass', 'fail'):
            st += run_lines(f'{case}.{sid}', kind == 'fail', '        ')
        elif kind == 'coe':
            st.append(f'        continue-on-error: {rnd.choice(COES).format(p=prev)}')
            st += run_lines(f'{case}.{sid}', True, '        ')
        elif kind == 'comp':
            if rnd.random() < 0.5:
                st.append(f'        continue-on-error: {rnd.choice(COES).format(p=prev)}')
            st += [f'        uses: ./.github/actions/c{rnd.randrange(ncomp)}', '        with:',
                   f'          tag: {case}.{sid}']
        elif kind == 'node':
            act = rnd.choice(list(NODE))
            fail = rnd.random() < 0.35
            if fail and rnd.random() < 0.5:
                st.append(f'        continue-on-error: {rnd.choice(COES).format(p=prev)}')
            st += [f'        uses: ./.github/actions/{act}', '        with:', f'          tag: {case}.{sid}',
                   f"          fail: '{str(fail).lower()}'", '          status: ${{ job.status }}',
                   '          steps: ${{ toJSON(steps) }}']
            if rnd.random() < 0.12:
                st.append("          postfail: 'true'")
            kind = 'node:' + act
        elif kind == 'checkout':
            st.append('        uses: actions/checkout@v4')
        elif kind == 'cache':
            st += ['        uses: actions/cache@v4', '        with:', '          path: xwc',
                   f'          key: xw-${{{{ github.run_id }}}}-${{{{ github.run_attempt }}}}-{case}-{sid}']
        lines += st
        kinds.append((sid, kind))
    lines += ['      - name: end', '        if: always()', '        shell: bash', '        env:',
              '          JS: ${{ job.status }}', '          S: ${{ toJSON(steps) }}',
              f'        run: echo "DIFF::{case}.end=$JS|{COMPACT}"']
    return lines, kinds


def main():
    name, seed, nfiles, njobs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    rnd = random.Random(seed)
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    for a, pif in NODE.items():
        ad = os.path.join(d, '.github', 'actions', a)
        os.makedirs(ad)
        open(os.path.join(ad, 'action.yml'), 'w', newline='\n').write(node_yml(a, pif))
        open(os.path.join(ad, 'main.js'), 'w', newline='\n').write(MAIN_JS)
        open(os.path.join(ad, 'post.js'), 'w', newline='\n').write(POST_JS)
        if a == 'n-pre':
            open(os.path.join(ad, 'pre.js'), 'w', newline='\n').write(PRE_JS)
    ncomp = 8
    meta = {'composites': {}, 'cases': {}}
    for c in range(ncomp):
        txt, desc = gen_composite(rnd, f'c{c}', c)
        ad = os.path.join(d, '.github', 'actions', f'c{c}')
        os.makedirs(ad)
        open(os.path.join(ad, 'action.yml'), 'w', newline='\n').write(txt)
        meta['composites'][f'c{c}'] = desc
    for f in range(nfiles):
        lines = [f'name: f{f}', 'on: push', 'jobs:']
        for j in range(njobs):
            case = f'f{f}j{j}'
            jl, kinds = gen_job(rnd, case, ncomp)
            lines += jl
            meta['cases'][case] = kinds
        open(os.path.join(wd, f'f{f}.yml'), 'w', newline='\n').write('\n'.join(lines) + '\n')
    open(os.path.join(d, 'xw-meta.json'), 'w', newline='\n').write(json.dumps(meta, indent=1))
    open(os.path.join(d, 'README.md'), 'w', newline='\n').write(f'XW step fuzz, seed {seed}\n')
    print('wrote', d)


if __name__ == '__main__':
    main()
