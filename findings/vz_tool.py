#!/usr/bin/env python3
"""VZ: npm ci reuse (ADR 0071) and snapshots (ADR 0100) need several lci runs in ONE clone,
without --no-cache. difftest.py/local.py re-clone and pass --no-cache, so they never reuse.

Fixture layout: fixtures/vz-<name>/ = files of commit 1; fixtures/vz-<name>/_v2, _v3 ... = overlays
(files copied over the tree, then a new commit each); fixtures/vz-<name>/vz.json:
  {"lci_args": [...],            # every lci run (e.g. ["--isolate"])
   "control": true,              # after the last commit, one more run with --no-cache
   "delete": {"2": ["path"]}}    # files removed before commit N (optional)

Usage (from D:\\Coding\\lci-difftest):
  python findings/vz_tool.py publish <fx>   # commits pushed one by one to fx/<fx> (each starts a GitHub run)
  python findings/vz_tool.py win <fx>       # lci on Windows, one run per commit (+ control)
  python findings/vz_tool.py linux <fx>     # same in WSL (/tmp/vz)
  python findings/vz_tool.py gh <fx>        # GitHub results per commit
  python findings/vz_tool.py compare <fx>   # table: markers/steps per commit, lci vs GitHub
  python findings/vz_tool.py all <fx>...
"""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as d  # noqa: E402
from local import norm_status  # noqa: E402
d.norm_status = norm_status

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass

PC = ['-c', 'http.postBuffer=1048576']


def vzcfg(name):
    p = os.path.join(ROOT, 'fixtures', name, 'vz.json')
    return json.load(open(p)) if os.path.exists(p) else {}


def overlays(name):
    src = os.path.join(ROOT, 'fixtures', name)
    return sorted([x for x in os.listdir(src) if x.startswith('_v') and os.path.isdir(os.path.join(src, x))],
                  key=lambda x: int(x[2:]))


def copy_base(src, dst):
    for e in os.listdir(src):
        if e.startswith('_v') or e == 'vz.json':
            continue
        s = os.path.join(src, e)
        if os.path.isdir(s):
            shutil.copytree(s, os.path.join(dst, e), dirs_exist_ok=True)
        else:
            shutil.copy2(s, os.path.join(dst, e))


def publish(name):
    src = os.path.join(ROOT, 'fixtures', name)
    cfg, dc = vzcfg(name), d.cfg(name)
    tmp = tempfile.mkdtemp(prefix='vzpub-')
    copy_base(src, tmp)
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(ROOT, '.gitattributes'), tmp)
    g = ['git', '-C', tmp]
    d.sh(g + ['init', '-q', '-b', 'fx/' + name])
    d.sh(g + ['config', 'core.autocrlf', 'false'])
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    shas = []
    steps = [None] + overlays(name)
    for i, ov in enumerate(steps, 1):
        if ov:
            shutil.copytree(os.path.join(src, ov), tmp, dirs_exist_ok=True, copy_function=shutil.copy)
        for rel in cfg.get('delete', {}).get(str(i), []):
            p = os.path.join(tmp, rel)
            if os.path.isdir(p):
                shutil.rmtree(p)
            elif os.path.exists(p):
                os.remove(p)
        d.sh(g + ['add', '-A'])
        for f in dc.get('exec', []):
            if os.path.exists(os.path.join(tmp, f)):
                d.sh(g + ['update-index', '--chmod=+x', f])
        subprocess.run(g + ['commit', '-qm', f'fixture {name} commit {i}'], check=True, env=env)
        sha = d.sh(g + ['rev-parse', 'HEAD']).strip()
        # first push may replace an old branch (force); later ones fast-forward
        for attempt in range(3):
            try:
                d.sh(['git'] + PC + ['-C', tmp, 'push', '-q'] + (['--force'] if i == 1 else []) + [d.URL, 'fx/' + name])
                break
            except subprocess.CalledProcessError:
                if attempt == 2:
                    raise
                time.sleep(10)
        shas.append({'sha': sha, 'pushed': time.time()})
        print('pushed', name, i, sha[:10])
        if i < len(steps):
            time.sleep(20)  # let GitHub start the run of this commit
    d.rmtree_rw(tmp)
    json.dump({'name': name, 'branch': 'fx/' + name, 'commits': shas},
              open(os.path.join(d.out_dir(name), 'vz-meta.json'), 'w'), indent=1)


def gh(name):
    m = json.load(open(os.path.join(d.out_dir(name), 'vz-meta.json')))
    for i, c in enumerate(m['commits'], 1):
        sub = f'{name}@c{i}'
        json.dump({'name': sub, 'branch': m['branch'], 'sha': c['sha'], 'pushed': c['pushed']},
                  open(os.path.join(d.out_dir(sub), 'meta.json'), 'w'), indent=1)
        d.gh(sub)


# ---------------- local side (runs on Windows and in WSL) ----------------

def parse(stdout, extra):
    res = {'jobs': {}, 'error': None, 'reused': [], 'summary': {}}
    try:
        env = json.loads(stdout)
    except Exception:
        res['error'] = 'bad json: ' + stdout[-800:]
        return res
    if env.get('error'):
        res['error'] = env['error']
    r = env.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['reused'] = full.get('reused', r.get('reused', [])) or []
    res['summary'] = {k: v for k, v in (full.get('summary') or r.get('summary') or {}).items() if 'step' in k or 'leg' in k}
    for job in full.get('jobs', r.get('jobs', [])):
        wf = job['key'].split('/')[0]
        for leg in job.get('legs') or []:
            steps, marks, notes = [], {}, []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), d.norm_status(st.get('conclusion') or st.get('status')), st.get('reason', '')])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    text = open(lp, encoding='utf-8', errors='replace').read()
                    for line in text.splitlines():
                        line = d.ANSI.sub('', line)
                        if 'lci: npm ci' in line or 'npm ci is not reused' in line or 'snapshot' in line.lower():
                            notes.append(line.strip()[-300:])
                        mm = d.MARK.match(line.rstrip('\r\n'))
                        if mm:
                            marks[mm.group(1)] = mm.group(2)
            res['jobs'][wf + '/' + leg.get('name', job['id'])] = {
                'conclusion': d.norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                'steps': steps, 'markers': marks, 'notes': notes}
    return res


def local(name, shas, branch, out, extra, control, lci):
    base = os.environ.get('VZ_WORK') or os.path.join(tempfile.gettempdir(), 'vz')
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, name)
    if os.path.exists(work):
        d.rmtree_rw(work)
    subprocess.run(['git'] + PC + ['clone', '-q', '--branch', branch, d.URL, work], check=True)
    runs = []
    plan = [(i, s, extra) for i, s in enumerate(shas, 1)]
    if control:
        plan.append((len(shas), shas[-1], extra + ['--no-cache']))
    for i, sha, args in plan:
        subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', branch, sha], check=True)
        subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
        subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + branch], capture_output=True)
        cmd = [lci, 'run', '--json', '--os-policy', 'strict'] + ([] if '--parallel' in args else ['--parallel', '1']) + args
        t0 = time.time()
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
        r = parse(p.stdout, args)
        r.update({'commit': i, 'sha': sha, 'cmd': cmd[1:], 'exit': p.returncode, 'seconds': round(time.time() - t0, 1)})
        if p.stderr.strip():
            r['stderr'] = p.stderr[-600:]
        runs.append(r)
        print('run', i, args, 'exit', p.returncode, 'reused', len(r['reused']), flush=True)
    json.dump({'host': sys.platform, 'work': work, 'runs': runs}, open(out, 'w', encoding='utf-8'), indent=1)


def win(name):
    m = json.load(open(os.path.join(d.out_dir(name), 'vz-meta.json')))
    c = vzcfg(name)
    local(name, [x['sha'] for x in m['commits']], m['branch'], os.path.join(d.out_dir(name), 'vz-windows.json'),
          c.get('lci_args', []), c.get('control', True), 'lci')


def linux(name):
    m = json.load(open(os.path.join(d.out_dir(name), 'vz-meta.json')))
    out = d.wsl_path(os.path.join(d.out_dir(name), 'vz-linux.json'))
    script = os.path.join(d.out_dir(name), 'vz-linux.sh')
    args = json.dumps({'shas': [x['sha'] for x in m['commits']], 'branch': m['branch'], 'out': out,
                       'cfg': vzcfg(name)})
    with open(script, 'w', newline='\n') as f:
        f.write('#!/bin/bash\nexport PATH="%s"\nexport VZ_WORK=/tmp/vz\ncd /tmp\n' % d.LINUX_PATH.replace('$HOME', '$HOME'))
        f.write("python3 %s _linux %s '%s'\n" % (d.wsl_path(os.path.abspath(__file__)), name, args.replace("'", "'\\''")))
    subprocess.run(['wsl', '-d', d.DISTRO, 'bash', d.wsl_path(script)], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def _linux(name, args):
    a = json.loads(args)
    c = a['cfg']
    local(name, a['shas'], a['branch'], a['out'], c.get('lci_args', []), c.get('control', True),
          os.path.expanduser('~/.local/bin/lci'))


def compare(name):
    od = d.out_dir(name)
    m = json.load(open(os.path.join(od, 'vz-meta.json')))
    ghs = []
    for i in range(1, len(m['commits']) + 1):
        p = os.path.join(d.out_dir(f'{name}@c{i}'), 'gh.json')
        ghs.append(json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'jobs': {}, 'runs': []})
    lines = [f'# {name}', '']
    for i, g in enumerate(ghs, 1):
        lines.append(f'GitHub commit {i}: ' + ', '.join(f"{r['url']} ({r['conclusion']})" for r in g['runs']))
    for host in ('windows', 'linux'):
        p = os.path.join(od, f'vz-{host}.json')
        if not os.path.exists(p):
            continue
        data = json.load(open(p, encoding='utf-8'))
        want = 'windows' if host == 'windows' else 'ubuntu'
        for r in data['runs']:
            g = ghs[r['commit'] - 1]
            lines += ['', f"## {host} run c{r['commit']} {' '.join(r['cmd'][3:])} exit={r['exit']} reused={[x.get('step') for x in r['reused']]}"]
            if r.get('error'):
                lines.append(f"  error: {json.dumps(r['error'])[:400]}")
            for jk, lj in sorted(r['jobs'].items()):
                other = 'ubuntu' if want == 'windows' else 'windows'
                if other in jk and lj['conclusion'] == 'skipped':
                    continue  # leg of the other OS (os-policy strict)
                gj = g['jobs'].get(jk)
                if gj is None:
                    for gk, gv in g['jobs'].items():
                        if gk.split('/')[-1].split(' (')[0] == jk.split('/')[-1].split(' (')[0] and want in (gv.get('os') or gk):
                            gj = gv
                            break
                diffs = []
                if gj is None:
                    diffs.append('no GitHub job')
                else:
                    if gj['conclusion'] != lj['conclusion']:
                        diffs.append(f"conclusion gh={gj['conclusion']} lci={lj['conclusion']}")
                    for k in sorted(set(gj['markers']) | set(lj['markers'])):
                        if gj['markers'].get(k) != lj['markers'].get(k):
                            diffs.append(f"{k}: gh={gj['markers'].get(k)!r} lci={lj['markers'].get(k)!r}")
                    gs = [s for s in gj['steps'] if s[0] not in ('Set up job', 'Complete job') and not s[0].startswith('Post ')]
                    for ls_ in lj['steps']:
                        for s in gs:
                            if s[0] == ls_[0] and s[1] != ls_[1]:
                                diffs.append(f"step {s[0]!r}: gh={s[1]} lci={ls_[1]} {ls_[2]}")
                lines.append(f"- {jk}: {'MATCH' if not diffs else 'DIFF'}")
                lines += ['    ' + x for x in diffs]
                for n in lj.get('notes', [])[:6]:
                    lines.append('    note: ' + n[:220])
    text = '\n'.join(lines) + '\n'
    open(os.path.join(od, 'vz-report.md'), 'w', encoding='utf-8').write(text)
    print(text)


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == '_linux':
        return _linux(names[0], names[1])
    for n in names:
        if cmd in ('publish', 'all'):
            publish(n)
        if cmd in ('win', 'all'):
            win(n)
        if cmd in ('linux', 'all'):
            try:
                linux(n)
            except subprocess.CalledProcessError as e:
                print('linux failed', n, e)
        if cmd in ('gh', 'all'):
            gh(n)
        if cmd in ('compare', 'all'):
            compare(n)


if __name__ == '__main__':
    main()
