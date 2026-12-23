#!/usr/bin/env python3
"""NH rounds: nh_run.py pub|gh|local|cmp <fixture>... [-m S,I,R,P,H]

difftest.json holds later commits as {"B": {path: text | [old, new] | null}, "C": {...}} (as nd_run.py). pub pushes the fixture
folder and then each later commit as its own push, so GitHub runs every stage; gh writes out/<fx>/gh-<stage>.json; local runs
the stages of nd_run.py in one clone per mode (A, A2, B, C); cmp compares stage by stage. H is --hosted.
Env: DT_HOME, DIFFTEST_WORK, TMPDIR, LCI.
"""
import concurrent.futures as cf, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nd_run as R
D, L = R.D, R.L
R.MODES['H'] = ['--hosted', '--no-cache']
STAGES = 'ABC'


def smeta(n, s):
    return os.path.join(D.out_dir(n), 'meta-%s.json' % s)


def pub(n):
    D.publish(n); m = D.meta(n); json.dump(m, open(smeta(n, 'A'), 'w'))
    env = L.clean_env(); w = os.path.join(env['DIFFTEST_WORK'], 'pub-' + n); shutil.rmtree(w, ignore_errors=True)
    if not (D.cfg(n).get('B') or D.cfg(n).get('C')):
        return
    subprocess.run(['git', 'clone', '-q', '--branch', m['branch'], D.URL, w], check=True, env=env)
    g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env, capture_output=True, text=True).stdout.strip()
    for s in 'BC':
        if D.cfg(n).get(s):
            R.edit(w, D.cfg(n)[s]); g('add', '-A'); g('commit', '-qm', 'commit ' + s)
            sha = g('rev-parse', 'HEAD')
            subprocess.run(['git', '-C', w, 'push', '-q', D.URL, 'HEAD:' + m['branch']], check=True)  # the caller's git auth
            json.dump(dict(m, sha=sha, pushed=time.time()), open(smeta(n, s), 'w'))
    shutil.rmtree(w)


def gh(n):
    m = open(os.path.join(D.out_dir(n), 'meta.json')).read()
    for s in STAGES:
        if os.path.exists(smeta(n, s)):
            shutil.copy(smeta(n, s), os.path.join(D.out_dir(n), 'meta.json')); D.gh(n)
            os.replace(os.path.join(D.out_dir(n), 'gh.json'), os.path.join(D.out_dir(n), 'gh-%s.json' % s))
    open(os.path.join(D.out_dir(n), 'meta.json'), 'w').write(m)
    shutil.copy(os.path.join(D.out_dir(n), 'gh-A.json'), os.path.join(D.out_dir(n), 'gh.json'))


def cmp(n, modes):
    G = {s: json.load(open(p)) for s in STAGES for p in [os.path.join(D.out_dir(n), 'gh-%s.json' % s)] if os.path.exists(p)}
    print('##', n)
    for s, g in G.items():
        print('  GitHub', s, [(r['conclusion'], r['url']) for r in g['runs']], {k.split('/', 1)[1]: v['conclusion'] for k, v in g['jobs'].items() if v['conclusion'] != 'success'})
    for mode in modes:
        f = os.path.join(D.out_dir(n), 'nd-%s.json' % mode)
        if not os.path.exists(f):
            continue
        r = json.load(open(f))
        for lab in r:
            g = G.get({'A2': 'A', 'Cx': 'C'}.get(lab, lab))
            if not g:
                continue
            d = R.diff(g['jobs'], r[lab]['jobs'], D.cfg(n).get('ignore_markers', []))
            print('  %s %-2s exit=%s %s' % (mode, lab, r[lab]['exit'], 'MATCH' if not d else ''), r[lab]['error'] or '', [q['id'] for q in r[lab].get('gaps') or []] or '')
            bad = {x.split(': conclusion')[0] for x in d if ': conclusion' in x}
            for x in d:
                if x.split(':')[0] in bad and ': conclusion' not in x: continue  # one line per job
                print('     -', x[:300])


if __name__ == '__main__':
    a = sys.argv[2:]; modes = ['S', 'I', 'R', 'P']
    if '-m' in a:
        i = a.index('-m'); modes = a[i + 1].split(','); a = a[:i] + a[i + 2:]
    if sys.argv[1] == 'local':
        with cf.ThreadPoolExecutor(int(os.environ.get('NH_J', '2'))) as ex:
            for f in [ex.submit(R.local, n, x) for n in a for x in modes]:
                try: f.result()
                except Exception as e: print('ERROR', repr(e)[:400])
    else:
        for n in a:
            {'pub': pub, 'gh': gh, 'cmp': lambda x: cmp(x, modes)}[sys.argv[1]](n)
