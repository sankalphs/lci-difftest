#!/usr/bin/env python3
"""WU slot test: one branch with commits A then B; lci --isolate runs A, then B in the SAME clone
(the stable slot of ADR 0122 is reused), and GitHub runs both pushes.

Usage (Windows, from D:\\Coding\\lci-difftest):
  python findings/wu_slot.py publish <name>          build A and B from findings/wu_slot_<name>.json, push A then B
  python findings/wu_slot.py local <name> <tag>      (Windows: python, WSL: python3) clone once, lci --isolate at A, then at B
  python findings/wu_slot.py gh <name>               GitHub jobs of A and B -> out/<name>/gh-A.json, gh-B.json
Spec: {"workflow": "<yaml>", "A": {path: text|{"text","mode"}}, "B": {...}}  (B lists the whole tree)
"""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import local as L  # noqa: E402

URL = 'https://github.com/sankalphs/lci-difftest.git'
os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def out_dir(name):
    d = os.path.join(ROOT, 'out', name)
    os.makedirs(d, exist_ok=True)
    return d


def publish(name):
    spec = json.load(open(os.path.join(HERE, 'wu_slot_' + name + '.json'), encoding='utf-8'))
    tmp = tempfile.mkdtemp(prefix='wuslot-')
    g = ['git', '-c', 'core.autocrlf=false', '-C', tmp]
    subprocess.run(g + ['init', '-q', '-b', 'fx/' + name], check=True)
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    shas = {}
    for c in ('A', 'B'):
        tree = dict(spec[c])
        tree['.github/workflows/slot.yml'] = spec['workflow']
        for k, v in spec.get('common', {}).items():
            tree.setdefault(k, v)
        for k, f in spec.get('files', {}).items():  # path in the tree -> file under ROOT
            tree.setdefault(k, open(os.path.join(ROOT, f), encoding='utf-8', newline='').read())
        subprocess.run(g + ['read-tree', '--empty'], check=True)
        for p, v in tree.items():
            if isinstance(v, str):
                v = {'text': v}
            blob = subprocess.run(g + ['hash-object', '-w', '--no-filters', '--stdin'], input=v['text'].encode('utf-8'),
                                  check=True, capture_output=True).stdout.decode().strip()
            subprocess.run(g + ['update-index', '--add', '--cacheinfo', v.get('mode', '100644') + ',' + blob + ',' + p], check=True)
        subprocess.run(g + ['commit', '-qm', name + ' ' + c], check=True, env=env)
        shas[c] = subprocess.run(g + ['rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(['git', '-C', tmp, 'push', '-q', '--force', '--no-verify', URL, 'fx/' + name], check=True)
        print('pushed', c, shas[c][:10])
        if c == 'A':
            time.sleep(20)  # two push events, two runs
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump({'name': name, 'branch': 'fx/' + name, 'sha': shas['B'], 'shas': shas, 'pushed': time.time()},
              open(os.path.join(out_dir(name), 'meta.json'), 'w'), indent=1)


def run_lci(work, out):
    cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', '--no-cache', '--isolate', '--parallel', '1']
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    res = {'cmd': cmd, 'exit': p.returncode, 'jobs': {}, 'notes': []}
    env = json.loads(p.stdout)
    r = env.get('result') or {}
    res['error'] = env.get('error')
    log_dir = r.get('log_dir') or ''
    full = json.load(open(os.path.join(log_dir, 'result.json'), encoding='utf-8')) if log_dir else {}
    for job in full.get('jobs', []):
        for leg in job.get('legs') or []:
            marks, steps, logs = {}, [], []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), L.norm_status(st.get('conclusion') or st.get('status'))])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    t = open(lp, encoding='utf-8', errors='replace').read()
                    marks.update(L.markers_from(t))
                    logs.append(t)
            res['jobs'][leg.get('name', job['id'])] = {'conclusion': L.norm_status(leg.get('status')), 'steps': steps,
                                                       'markers': marks, 'checkout_log': [l for t in logs for l in t.splitlines() if 'checkout:' in l]}
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
    print('lci', out, 'exit', p.returncode)


def local(name, tag):
    m = json.load(open(os.path.join(out_dir(name), 'meta.json')))
    base = os.environ.get('DIFFTEST_WORK') or os.path.join(tempfile.gettempdir(), 'lci-difftest-work')
    work = os.path.join(base, 'wu-slot-' + name)
    if os.path.exists(work):
        shutil.rmtree(work, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    # --no-checkout: the first checkout (A) is a fresh one, so the user's tree is clean at A.
    subprocess.run(['git', 'clone', '-q', '--no-checkout', '--branch', m['branch'], URL, work], check=True)
    for c in ('A', 'B', 'B0'):
        subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', m['branch'], m['shas'][c[0]]], check=True)
        subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
        subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + m['branch']], capture_output=True)
        st = subprocess.run(['git', '-C', work, 'status', '--porcelain'], capture_output=True, text=True).stdout
        print(c, 'user tree status:', repr(st))
        if c == 'B0':  # control: the same commit in a new workspace (no slot)
            os.environ['LCI_SLOTS'] = '0'
        run_lci(work, os.path.join(out_dir(name), tag + '-' + c + '.json'))
    os.environ.pop('LCI_SLOTS', None)


def gh(name):
    m = json.load(open(os.path.join(out_dir(name), 'meta.json')))
    for c in ('A', 'B'):
        runs = json.loads(subprocess.run(['gh', 'api', 'repos/sankalphs/lci-difftest/actions/runs?head_sha=' + m['shas'][c]],
                                         check=True, capture_output=True, text=True).stdout)['workflow_runs']
        res = {'runs': [r['html_url'] + ' ' + r['status'] + ' ' + str(r['conclusion']) for r in runs], 'jobs': {}}
        for r in runs:
            jobs = json.loads(subprocess.run(['gh', 'api', 'repos/sankalphs/lci-difftest/actions/runs/%d/jobs' % r['id']],
                                             check=True, capture_output=True, text=True).stdout)['jobs']
            for j in jobs:
                log = subprocess.run(['gh', 'api', '--allow-escape-sequences', 'repos/sankalphs/lci-difftest/actions/jobs/%d/logs' % j['id']],
                                     capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
                marks = L.markers_from('\n'.join(l.split(' ', 1)[-1] for l in log.splitlines()))
                res['jobs'][j['name']] = {'conclusion': j['conclusion'], 'url': j['html_url'], 'markers': marks}
        json.dump(res, open(os.path.join(out_dir(name), 'gh-' + c + '.json'), 'w', encoding='utf-8'), indent=1)
        print('gh', c, res['runs'])


def cmp(name, tag):
    osn = 'windows' if tag.startswith('win') else 'ubuntu'
    g = json.load(open(os.path.join(out_dir(name), 'gh-B.json'), encoding='utf-8'))['jobs']
    for c in ('B', 'B0'):
        loc = json.load(open(os.path.join(out_dir(name), tag + '-' + c + '.json'), encoding='utf-8'))['jobs']
        for k, v in loc.items():
            if osn not in k or v['conclusion'] == 'skipped':
                continue
            gm = g[k]['markers'] if k in g else {}
            print(tag, c, k, 'lci', v['conclusion'], 'gh', g.get(k, {}).get('conclusion'), v['checkout_log'][:1])
            for a in sorted(set(gm) | set(v['markers'])):
                if gm.get(a) != v['markers'].get(a):
                    print('   ', a, 'gh=', gm.get(a), 'lci=', v['markers'].get(a))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'cmp':
        cmp(sys.argv[2], sys.argv[3])
    if cmd == 'publish':
        publish(sys.argv[2])
    elif cmd == 'local':
        local(sys.argv[2], sys.argv[3])
    elif cmd == 'gh':
        gh(sys.argv[2])
