#!/usr/bin/env python3
"""QV helper.
  python findings/qv_tool.py win <fx>        lci run on Windows with --os-policy host (ubuntu jobs run here),
                                             writes out/<fx>/winhost.json (harness local.py format)
  python findings/qv_tool.py cmp <fx> [side] marker / job-name / result diffs, gh.json vs <side>.json
                                             (side: linux (default), winhost)
Scratch clones go to %TEMP%/qv-scratch."""
import json, os, subprocess, sys, tempfile

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://github.com/sankalphs/lci-difftest.git'


def win(fx):
    m = json.load(open(os.path.join(ROOT, 'out', fx, 'meta.json')))
    out = os.path.join(ROOT, 'out', fx, 'winhost.json')
    env = dict(os.environ, DIFFTEST_WORK=os.path.join(tempfile.gettempdir(), 'qv-scratch', 'work'),
               LCI=os.path.join(ROOT, 'findings', 'qv_lci.cmd'),
               GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
    subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'local.py'), URL, m['branch'], m['sha'], out,
                    '--parallel', '1'], check=True, env=env)
    print('winhost', fx, 'done')


def cmp(fx, side):
    d = os.path.join(ROOT, 'out', fx)
    g = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
    l = json.load(open(os.path.join(d, side + '.json'), encoding='utf-8'))
    cf = os.path.join(ROOT, 'fixtures', fx, 'cases.json')
    cases = json.load(open(cf, encoding='utf-8')) if os.path.exists(cf) else {}
    gm, lm = {}, {}
    for v in g['jobs'].values():
        gm.update(v['markers'])
    for v in l['jobs'].values():
        lm.update(v['markers'])
    n = 0
    for mk in sorted(set(gm) | set(lm)):
        if gm.get(mk) != lm.get(mk):
            cid = mk.split('_', 1)[1] if '_' in mk else mk
            print('%-8s GH=%-34r lci=%-34r %s' % (mk, gm.get(mk), lm.get(mk), str(cases.get(cid, ''))[:100]))
            n += 1
    gn = {k: v['conclusion'] for k, v in g['jobs'].items()}
    ln = {k: v['conclusion'] for k, v in l['jobs'].items()
          if not (v['conclusion'] == 'skipped' and 'os' in (v.get('reason') or ''))}
    for k in sorted(set(gn) - set(ln)):
        print('name only GH :', repr(k), gn[k])
    for k in sorted(set(ln) - set(gn)):
        print('name only lci:', repr(k), ln[k], l['jobs'][k].get('reason'))
    for k in sorted(set(gn) & set(ln)):
        if gn[k] != ln[k]:
            print('result      :', repr(k), 'GH', gn[k], 'lci', ln[k], l['jobs'][k].get('reason'))
    print('marker diffs', n, 'GH markers', len(gm), 'lci markers', len(lm), 'GH runs',
          [r.get('conclusion') for r in g.get('runs', [])])
    print('lci error:', json.dumps(l.get('error'))[:400])


def stem(k):
    import re
    return re.split(r' [\[(]', k, 1)[0]


def cmpj(fx, side):
    """per job: pair GitHub and lci jobs by workflow/job name stem (text before ' [' or ' (')."""
    d = os.path.join(ROOT, 'out', fx)
    g = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))['jobs']
    l = json.load(open(os.path.join(d, side + '.json'), encoding='utf-8'))['jobs']
    cf = os.path.join(ROOT, 'fixtures', fx, 'cases.json')
    cases = json.load(open(cf, encoding='utf-8')) if os.path.exists(cf) else {}
    gs = {stem(k): (k, v) for k, v in g.items()}
    ls = {stem(k): (k, v) for k, v in l.items()}
    for s in sorted(set(gs) | set(ls)):
        gk, gv = gs.get(s, (None, None))
        lk, lv = ls.get(s, (None, None))
        if gv is None or lv is None:
            print('only', 'GH ' if lv is None else 'lci', repr(gk or lk), (gv or lv)['conclusion'])
            continue
        if gk != lk or gv['conclusion'] != lv['conclusion']:
            print('JOB', s, '\n   GH ', repr(gk), gv['conclusion'], '\n   lci', repr(lk), lv['conclusion'], lv.get('reason'))
        for mk in sorted(set(gv['markers']) | set(lv['markers'])):
            a, b = gv['markers'].get(mk), lv['markers'].get(mk)
            if a != b:
                cid = mk.split('_', 1)[1] if '_' in mk else mk
                print('  %s %-6s GH=%-30r lci=%-30r %s' % (s[:22], mk, a, b, str(cases.get(cid, ''))[:60]))


if __name__ == '__main__':
    if sys.argv[1] == 'cmpj':
        cmpj(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'linux')
    elif sys.argv[1] == 'win':
        win(sys.argv[2])
    else:
        cmp(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'linux')
