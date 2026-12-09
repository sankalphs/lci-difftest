"""VX: push scenarios for event filters. Builds a scratch repo, pushes refs in order, probes lci before each measured push.

Usage (from D:\\Coding\\lci-difftest):
  python findings/vx_tool.py build <scn>   build + push + probe (Windows and WSL) -> out/vx/<scn>/
  python findings/vx_tool.py gh <scn>      GitHub runs of each probed SHA (+ ctl markers) -> out/vx/<scn>/gh.json
  python findings/vx_tool.py cmp <scn>     table -> out/vx/<scn>/report.md
  python findings/vx_tool.py all <scn>
  python findings/vx_tool.py wslprobe <scn> <label>   (re-run the WSL probe from the saved copy)
Scenarios: see SCN at the end (names carry a suffix digit, e.g. up1, tg1, mg1).
Fixture files: fixtures/vx-push (or fixtures/<fixture> when SCN gives one).\n"""
import json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = 'sankalphs/lci-difftest'
URL = 'https://github.com/' + REPO + '.git'
DISTRO = 'Ubuntu-26.04'
LINUX_PATH = '$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
WORK = os.path.join(tempfile.gettempdir(), 'vx')
GENV = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576',
            GIT_AUTHOR_NAME='vx', GIT_AUTHOR_EMAIL='vx@example.invalid', GIT_COMMITTER_NAME='vx',
            GIT_COMMITTER_EMAIL='vx@example.invalid')
MARK = re.compile(r'^(?:\S+Z )?DIFF::([A-Za-z0-9_.\-]+)=(.*)$')


def wsl_path(p):
    p = os.path.abspath(p).replace('\\', '/')
    return '/mnt/' + p[0].lower() + p[2:]


def rmtree(p):
    def onerr(f, path, _):
        os.chmod(path, 0o700)
        f(path)
    if os.path.exists(p):
        shutil.rmtree(p, onexc=onerr)


def od(scn):
    d = os.path.join(ROOT, 'out', 'vx', scn)
    os.makedirs(d, exist_ok=True)
    return d


class S:
    def __init__(self, scn, fixture='vx-push', probe_args=()):
        self.scn, self.dir, self.fixture = scn, os.path.join(WORK, scn), fixture
        self.probes, self.pushes, self.probe_args = [], [], list(probe_args)
        rmtree(self.dir)
        os.makedirs(self.dir)
        self.git('init', '-q', '-b', 'vxinit')
        self.git('config', 'core.autocrlf', 'false')
        self.git('remote', 'add', 'origin', URL)

    def git(self, *a, check=True):
        p = subprocess.run(['git', '-C', self.dir, *a], capture_output=True, text=True, encoding='utf-8', env=GENV)
        if check and p.returncode:
            raise SystemExit(f'git {a}: {p.stderr}')
        return p.stdout.strip()

    def write(self, rel, text):
        p = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
        open(p, 'w', encoding='utf-8', newline='\n').write(text)

    def copy_fixture(self):
        src = os.path.join(ROOT, 'fixtures', self.fixture)
        for dp, dn, fn in os.walk(src):
            for f in fn:
                if f == 'difftest.json':
                    continue
                s = os.path.join(dp, f)
                d = os.path.join(self.dir, os.path.relpath(s, src))
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copyfile(s, d)

    def commit(self, msg, **edits):
        for rel, text in edits.items():
            self.write(rel.replace('__', '/'), text)
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', msg)
        return self.git('rev-parse', 'HEAD')

    def push(self, *specs, force=False):
        args = ['push', '-q'] + (['--force'] if force else []) + ['origin', *specs]
        for i in range(3):
            p = subprocess.run(['git', '-C', self.dir, *args], capture_output=True, text=True, env=GENV)
            if p.returncode == 0:
                self.pushes.append({'specs': list(specs), 't': time.time()})
                return
            print('push retry', specs, p.stderr[-300:], flush=True)
        raise SystemExit('push failed ' + str(specs))

    def probe(self, label, branch, extra=()):
        sha = self.git('rev-parse', 'HEAD')
        o = od(self.scn)
        args = self.probe_args + list(extra)
        subprocess.run([sys.executable, os.path.join(HERE, 'vx_probe.py'), self.dir, os.path.join(o, label + '-win.json'), *args])
        copy = os.path.join(o, 'repo-' + label)  # saved copy for the WSL probe (and re-runs)
        rmtree(copy)
        shutil.copytree(self.dir, copy, ignore=shutil.ignore_patterns('lci'))
        self.probes.append({'label': label, 'sha': sha, 'branch': branch, 'args': args})
        json.dump({'scn': self.scn, 'probes': self.probes}, open(os.path.join(o, 'meta.json'), 'w'), indent=1)
        wslprobe(self.scn, label)


def wslprobe(scn, label):
    o = od(scn)
    meta = json.load(open(os.path.join(o, 'meta.json')))
    args = next(p['args'] for p in meta['probes'] if p['label'] == label)
    script = os.path.join(o, 'wsl_probe.sh')
    open(script, 'w', newline='\n').write(
        '#!/bin/bash\nexport PATH=' + LINUX_PATH + '\nsrc="$1"; dst="$2"; out="$3"; shift 3\n'
        'rm -rf "$dst"; mkdir -p "$(dirname "$dst")"; cp -r "$src" "$dst"\n'
        'cd "$dst" && git config core.filemode false && git reset -q && python3 "' + wsl_path(os.path.join(HERE, 'vx_probe.py')) + '" "$dst" "$out" "$@"\n')
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', DISTRO, '--cd', '/tmp', '-e', 'bash', wsl_path(script), wsl_path(os.path.join(o, 'repo-' + label)),
                    f'/tmp/vx-work/{scn}-{label}', wsl_path(os.path.join(o, label + '-linux.json')), *args], env=env)


def api(path):
    for i in range(4):
        p = subprocess.run(['gh', 'api', path], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if p.returncode == 0:
            return p.stdout
        time.sleep(5)
    return ''


def gh(scn, settle=60, limit=1500):
    o = od(scn)
    meta = json.load(open(os.path.join(o, 'meta.json')))
    t0 = time.time()
    while True:
        res, busy = {}, False
        for pr in meta['probes']:
            j = json.loads(api(f'repos/{REPO}/actions/runs?head_sha={pr["sha"]}&per_page=100') or '{}')
            runs = []
            for r in j.get('workflow_runs', []):
                runs.append({'id': r['id'], 'path': r['path'].split('/')[-1], 'event': r['event'], 'branch': r['head_branch'],
                             'status': r['status'], 'conclusion': r['conclusion'], 'url': r['html_url']})
                busy |= r['status'] != 'completed'
            res[pr['label']] = {'sha': pr['sha'], 'branch': pr['branch'], 'runs': runs}
        if (not busy and time.time() - t0 > settle) or time.time() - t0 > limit:
            break
        time.sleep(20)
    for lab, x in res.items():
        for r in x['runs']:
            if r['path'] == 'ctl.yml' and r['branch'] == x['branch']:
                jobs = json.loads(api(f'repos/{REPO}/actions/runs/{r["id"]}/jobs') or '{}').get('jobs', [])
                marks = {}
                for jb in jobs:
                    lg = subprocess.run(['gh', 'run', 'view', '-R', REPO, '--job', str(jb['id']), '--log'], capture_output=True,
                                        text=True, encoding='utf-8', errors='replace').stdout
                    for line in lg.splitlines():
                        m = MARK.match(line.split('\t')[-1].strip().lstrip('\ufeff'))
                        if m:
                            marks[m.group(1)] = m.group(2)
                r['markers'] = marks
    json.dump(res, open(os.path.join(o, 'gh.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('gh', scn, {k: len(v['runs']) for k, v in res.items()})


def lci_set(x):
    if not x:
        return None, {}
    ran = set()
    for k, j in (x.get('jobs') or {}).items():
        if not str(j.get('status', '')).startswith('skip'):
            ran.add(k.split('/')[0])
    if not x.get('jobs'):
        ran = {f.split('/')[-1] for f, w in x.get('wf', {}).items() if not str(w.get('status', '')).startswith('skip')}
    m = {}
    for k, j in (x.get('jobs') or {}).items():
        if k.startswith('ctl.yml'):
            m = j.get('markers', {})
    return ran, m


def cmp(scn):
    o = od(scn)
    meta = json.load(open(os.path.join(o, 'meta.json')))
    g = json.load(open(os.path.join(o, 'gh.json'), encoding='utf-8'))
    L = [f'# {scn}', '']
    for pr in meta['probes']:
        lab = pr['label']
        gx = g.get(lab, {})
        gruns = [r for r in gx.get('runs', []) if r['event'] == 'push' and r['branch'] == pr['branch']]
        gset = {r['path'] for r in gruns}
        gm = next((r.get('markers', {}) for r in gruns if r['path'] == 'ctl.yml'), {})
        L.append(f'## {lab} {pr["branch"]} {pr["sha"][:10]}')
        L.append('GitHub: ' + ', '.join(sorted(gset)) + '  ' + ' '.join(str(r['id']) for r in gruns if r['path'] == 'ctl.yml'))
        for side in ('win', 'linux'):
            p = os.path.join(o, f'{lab}-{side}.json')
            x = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
            ran, lm = lci_set(x)
            if ran is None:
                L.append(f'- {side}: no probe')
                continue
            only_l, only_g = sorted(ran - gset), sorted(gset - ran)
            md = {k: (gm.get(k), lm.get(k)) for k in sorted(set(gm) | set(lm)) if gm.get(k) != lm.get(k)}
            st = 'MATCH' if not only_l and not only_g and not md else 'DIFF'
            L.append(f'- {side}: {st} only-lci={only_l} only-gh={only_g}')
            for k, (a, b) in md.items():
                L.append(f'  - marker {k}: gh={a!r} lci={b!r}')
            notes = {f.split('/')[-1]: (w.get('filter'), w.get('notes')) for f, w in (x.get('wf') or {}).items()
                     if f.split('/')[-1] in set(only_l) | set(only_g)}
            for f, n in notes.items():
                L.append(f'  - {f}: {n}')
            if x.get('plan_error') or x.get('run_error'):
                L.append(f'  - error: {str(x.get("plan_error") or "")[:300]} {str(x.get("run_error") or "")[:300]}')
        L.append('')
    open(os.path.join(o, 'report.md'), 'w', encoding='utf-8').write('\n'.join(L))
    print('\n'.join(L))


# ---------------------------------------------------------------- scenarios

def scn_up(s, n):
    """Branch created from origin/<base> keeps that upstream; second push after merging the moved base."""
    b, base = f'fx/vx-up{n}', f'fx/vx-up{n}-base'
    s.copy_fixture()
    s.commit('vx up base')
    s.push(f'HEAD:refs/heads/{base}', force=True)
    s.git('checkout', '-q', '-b', b, f'origin/{base}')
    print('upstream', s.git('rev-parse', '--abbrev-ref', '@{upstream}'))
    s.commit('up c1 a', **{'a__a.txt': 'a1\n'})
    s.probe('p1', b)
    s.push(b)
    s.git('checkout', '-q', '--detach', f'origin/{base}')
    s.commit('up x c', **{'c__c.txt': 'c1\n'})
    s.push(f'HEAD:refs/heads/{base}')
    s.git('checkout', '-q', b)
    s.git('merge', '-q', '--no-ff', '--no-edit', '-m', 'up merge base', f'origin/{base}')
    s.commit('up c2 b', **{'b__b.txt': 'b1\n'})
    s.probe('p2', b)
    s.push(b)


def scn_tg(s, n):
    """New branches on commits that only a pushed tag has."""
    base = f'fx/vx-tg{n}-base'
    s.copy_fixture()
    b0 = s.commit('vx tg base')
    s.push(f'HEAD:refs/heads/{base}', force=True)
    ta, tc = f'fxtag-vx-tg{n}a', f'fxtag-vx-tg{n}c'
    s.git('checkout', '-q', '--detach', b0)
    s.commit('tg t1 a', **{'a__a.txt': 'a1\n'})
    s.git('tag', ta)
    s.git('checkout', '-q', '--detach', b0)
    s.commit('tg t2 c', **{'c__c.txt': 'c1\n'})
    s.git('tag', tc)
    s.push(f'refs/tags/{ta}', f'refs/tags/{tc}')
    s.git('checkout', '-q', '-b', f'fx/vx-tgb{n}', ta)
    s.commit('tg c2 b', **{'b__b.txt': 'b1\n'})
    s.probe('on-tag', f'fx/vx-tgb{n}')
    s.push(f'fx/vx-tgb{n}')
    s.git('checkout', '-q', '-b', f'fx/vx-tgz{n}', tc)
    s.probe('at-tag', f'fx/vx-tgz{n}')
    s.push(f'fx/vx-tgz{n}')


def scn_mg(s, n):
    """New branch whose only new commit is a merge of two pushed branches (and one with a commit after it)."""
    s.copy_fixture()
    b0 = s.commit('vx mg base')
    s.push(f'HEAD:refs/heads/fx/vx-mg{n}-base', force=True)
    l1 = s.commit('mg l1 a', **{'a__a.txt': 'a1\n'})
    s.push(f'HEAD:refs/heads/fx/vx-mgl{n}-base', force=True)
    s.git('checkout', '-q', '--detach', b0)
    r1 = s.commit('mg r1 b', **{'b__b.txt': 'b1\n'})
    s.push(f'HEAD:refs/heads/fx/vx-mgr{n}-base', force=True)
    s.git('checkout', '-q', '-b', f'fx/vx-mg{n}', l1)
    s.git('merge', '-q', '--no-ff', '--no-edit', '-m', 'mg merge r1', r1)
    s.probe('merge-only', f'fx/vx-mg{n}')
    s.push(f'fx/vx-mg{n}')
    s.git('checkout', '-q', '-b', f'fx/vx-mgd{n}', l1)
    s.git('merge', '-q', '--no-ff', '--no-edit', '-m', 'mgd merge r1', r1)
    s.commit('mgd d', **{'d__d.txt': 'd1\n'})
    s.probe('merge-then-d', f'fx/vx-mgd{n}')
    s.push(f'fx/vx-mgd{n}')


def scn_upm(s, n):
    """Minimal F2: as up, then a control probe with the upstream set to origin/<branch>."""
    b, base = f'fx/vx-upm{n}', f'fx/vx-upm{n}-base'
    s.copy_fixture()
    s.commit('vx upm base')
    s.push(f'HEAD:refs/heads/{base}', force=True)
    s.git('checkout', '-q', '-b', b, f'origin/{base}')
    s.commit('upm c1 a', **{'a__a.txt': 'a1\n'})
    s.push(b)
    s.git('checkout', '-q', '--detach', f'origin/{base}')
    s.commit('upm x c', **{'c__c.txt': 'c1\n'})
    s.push(f'HEAD:refs/heads/{base}')
    s.git('checkout', '-q', b)
    s.git('merge', '-q', '--no-ff', '--no-edit', '-m', 'upm merge base', f'origin/{base}')
    print('upstream', s.git('rev-parse', '--abbrev-ref', '@{upstream}'))
    s.probe('merged', b)
    s.git('branch', f'--set-upstream-to=origin/{b}')
    print('upstream', s.git('rev-parse', '--abbrev-ref', '@{upstream}'))
    s.probe('control', b)
    s.push(b)


SCN = {'up': scn_up, 'tg': scn_tg, 'mg': scn_mg, 'upm': scn_upm}
FIXTURE = {'upm': 'vx-min-upstream'}


def build(scn):
    kind, n = re.match(r'([a-z]+)(\d+)$', scn).groups()
    s = S(scn, FIXTURE.get(kind, 'vx-push'))
    SCN[kind](s, n)
    print('built', scn, s.probes)


def main():
    cmd, scn = sys.argv[1], sys.argv[2]
    if cmd in ('build', 'all'):
        build(scn)
    if cmd in ('gh', 'all'):
        gh(scn)
    if cmd in ('cmp', 'all'):
        cmp(scn)
    if cmd == 'wslprobe':
        wslprobe(scn, sys.argv[3])


if __name__ == '__main__':
    main()
