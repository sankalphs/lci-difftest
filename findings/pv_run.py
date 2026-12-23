#!/usr/bin/env python3
"""Fixtures whose bug needs more than one run: pv_run.py pub|local|local0 <fixture>...

pub: pushes fx/<fixture> with one commit per entry of "history" in difftest.json ([message, {path: text}]), each with .github.
local: clones the branch (no upstream) and runs lci --isolate --no-cache at each of the last commits, oldest first, then once more
at the last one ("again"). local0: the same with LCI_SLOTS=0. The last result goes to out/<fixture>/linux.json, so
`linux_host.py gh|compare <fixture>` works. "clone": extra git clone arguments; "reset": the last commit gets a new id, as an
unpushed commit has. Env: DT_HOME, DIFFTEST_WORK, LCI.
"""
import json, os, shutil, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D, linux_host as L, local as M  # noqa: E402

ID = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
          GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')


def pub(n):
    t = tempfile.mkdtemp(prefix='pv-'); src = os.path.join(ROOT, 'fixtures', n)
    g = lambda *a: subprocess.run(['git', '-C', t, *a], check=True, env=ID, capture_output=True, text=True).stdout.strip()
    shutil.copytree(src, t, dirs_exist_ok=True)
    g('init', '-q', '-b', 'fx/' + n); g('add', '-A'); g('commit', '-qm', 'fixture ' + n)
    for msg, files in D.cfg(n).get('history', []):
        for p, text in files.items():
            open(os.path.join(t, p), 'w').write(text)
        g('add', '-A'); g('commit', '-qm', msg)
    sha = g('rev-parse', 'HEAD')
    subprocess.run(['git', '-C', t, 'push', '-q', '--force', D.URL, 'fx/' + n], check=True)
    json.dump({'name': n, 'branch': 'fx/' + n, 'sha': sha, 'pushed': time.time()}, open(os.path.join(D.out_dir(n), 'meta.json'), 'w'), indent=1)
    shutil.rmtree(t); print('published', n, sha[:10])


def local(n, slots=True):
    c, m, env = D.cfg(n), D.meta(n), L.clean_env()
    if not slots:
        env['LCI_SLOTS'] = '0'
    w = os.path.join(env['DIFFTEST_WORK'], n); shutil.rmtree(w, ignore_errors=True)
    g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env, capture_output=True, text=True).stdout.strip()
    subprocess.run(['git', 'clone', '-q', *c.get('clone', []), '--branch', m['branch'], D.URL, w], check=True, env=env)
    g('branch', '--unset-upstream'); g('update-ref', '-d', 'refs/remotes/origin/' + m['branch'])
    k = len(c.get('history', []))
    for i in list(range(k, -1, -1)) + [-1]:
        if i >= 0:
            g('checkout', '-q', '-B', m['branch'], '%s~%d' % (m['sha'], i))
        if i == 0 and c.get('reset'):
            g('commit', '-q', '--amend', '--no-edit', '--reset-author', '--date=2026-01-01T00:00:00')
        lab = 'commit %d' % (k - i + 1) if i >= 0 else 'again'
        cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--no-cache'] + c.get('lci_args', ['--isolate'])
        p = subprocess.run(cmd, cwd=w, env=env, capture_output=True, text=True, timeout=150)
        try:
            ld = json.loads(p.stdout)['result']['log_dir']; full = json.load(open(ld + '/result.json'))
        except Exception:
            print(lab, 'exit', p.returncode, p.stdout[-500:], p.stderr[-500:]); continue
        res = {'host': 'linux', 'cmd': cmd, 'exit': p.returncode, 'work': w, 'jobs': {}, 'error': None, 'gaps': full.get('gaps', []), 'skipped_actions': []}
        print('%-9s exit=%s' % (lab, p.returncode))
        for job in full['jobs']:
            for leg in job.get('legs') or [{'status': job.get('status'), 'steps': []}]:
                marks, codes, steps, fail = {}, [], [], ''
                for st in leg.get('steps') or []:
                    lp = os.path.join(ld, st.get('log') or '')
                    t = open(lp, errors='replace').read() if st.get('log') and os.path.isfile(lp) else ''
                    marks.update(M.markers_from(t)); steps.append([st.get('name'), M.norm_status(st.get('conclusion')), st.get('reason', '')])
                    if st.get('outcome') == 'failure':
                        fail = fail or '%s: %s' % (st['name'][:40], t.strip()[-330:].replace('\n', ' / '))
                        if st.get('exit_code') not in (None, 0, -1): codes.append(st['exit_code'])
                res['jobs'][job['key'].split('/')[0] + '/' + (leg.get('name') or job['id'])] = {'conclusion': M.norm_status(leg.get('status')), 'reason': '', 'error': '', 'steps': steps, 'markers': marks, 'exit_codes': codes}
                print('   ', job['id'], leg.get('status'), marks, fail)
        if slots:
            json.dump(res, open(os.path.join(D.out_dir(n), 'linux.json'), 'w'), indent=1)


if __name__ == '__main__':
    for n in sys.argv[2:]:
        print('##', n, flush=True)
        {'pub': pub, 'local': local, 'local0': lambda x: local(x, False)}[sys.argv[1]](n)
