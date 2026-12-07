#!/usr/bin/env python3
"""XM: on.push filter fuzz. Publish one fresh commit per ref (branches + tags), collect GitHub runs per sha,
run `lci plan --json` per ref on Windows and in WSL, compare which workflows run.

  python findings/xm_gen.py
  python findings/xm_tool.py pub <fixture>      build + push (writes out/<fx>/xm-meta.json, build repo in out/<fx>/build)
  python findings/xm_tool.py gh <fixture>       wait for runs, write out/<fx>/xm-gh.json
  python findings/xm_tool.py win <fixture>      lci plan per ref on Windows  -> xm-windows.json
  python findings/xm_tool.py wsl <fixture>      lci plan per ref in WSL      -> xm-linux.json
  python findings/xm_tool.py cmp <fixture>      write out/<fx>/xm-report.md
  python findings/xm_tool.py all <fixture>...   pub, then win+wsl+gh, then cmp
  python findings/xm_tool.py clean <fixture>    delete every pushed ref of the fixture on GitHub

fixtures/<fx>/xm.json: {"base": "<branch>", "refs": [{"kind": "branch"|"tag", "ref": name, "ops": [...] (zl_pub ops),
  "annotated": bool, "empty_commits": n, "ff": bool (push the base commit to the ref first)}]}
The base commit A holds the fixture files and is pushed to <base> with "[skip ci]". Each ref gets a commit with parent A
(or a chain of n empty commits). lci sees origin/<base> = A (and origin/<ref> = A for ff refs).
"""
import json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as d  # noqa: E402
import u_pub as u  # noqa: E402
import zl_pub as z  # noqa: E402

PERSON = dict(GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
              GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')


def cfg(name):
    return json.load(open(os.path.join(ROOT, 'fixtures', name, 'xm.json'), encoding='utf-8'))


def od(name):
    return d.out_dir(name)


def commit(tmp, tree, parents, msg, date):
    env = dict(os.environ, **PERSON, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    args = ['commit-tree', tree]
    for p in parents:
        args += ['-p', p]
    return z.run(tmp, args + ['-m', msg], env=env).decode().strip()


def build(name):
    spec = cfg(name)
    bdir = os.path.join(od(name), 'build')
    shutil.rmtree(bdir, ignore_errors=True)
    tmp = u.new_repo(spec['base'])
    u.copy_src(tmp, name)
    os.remove(os.path.join(tmp, 'xm.json'))
    u.write(tmp, 'nonce.txt', f'{name} {time.time()}\n')
    z.run(tmp, ['add', '-A'])
    tree_a = z.run(tmp, ['write-tree']).decode().strip()
    a = commit(tmp, tree_a, [], f'[skip ci] {name} base', '2026-12-07T01:00:00+00:00')
    z.run(tmp, ['update-ref', 'refs/heads/' + spec['base'], a])
    z.run(tmp, ['symbolic-ref', 'HEAD', 'refs/heads/' + spec['base']])
    idx = os.path.join(tmp, '.git', 'xm-index')
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    cache = {}
    refs = []
    for i, r in enumerate(spec['refs']):
        if r.get('empty_commits'):
            sha = a
            tree = tree_a
            if r.get('chain_files'):  # every commit adds the file n/<k>.txt
                if os.path.exists(idx):
                    os.remove(idx)
                z.run(tmp, ['read-tree', tree_a], env=env)
            for k in range(r['empty_commits']):
                if r.get('chain_files'):
                    z.apply(tmp, [['w', f'n/{k}.txt', f'{k}\n']], env, cache)
                    tree = z.run(tmp, ['write-tree'], env=env).decode().strip()
                sha = commit(tmp, tree, [sha], f'{name} {r["ref"]} commit {k + 1}', f'2026-12-07T{2 + k // 3600:02d}:{k // 60 % 60:02d}:{k % 60:02d}+00:00')
        else:
            if os.path.exists(idx):
                os.remove(idx)
            z.run(tmp, ['read-tree', tree_a], env=env)
            z.apply(tmp, r.get('ops', []), env, cache)
            tree = z.run(tmp, ['write-tree'], env=env).decode().strip()
            sha = commit(tmp, tree, [a], f'{name} {r["ref"]}', '2026-12-07T03:00:00+00:00')
        z.run(tmp, ['update-ref', f'refs/xm/{i}', sha])
        e = dict(r, sha=sha)
        e.pop('ops', None)
        if r['kind'] == 'tag':
            if r.get('annotated'):
                tenv = dict(os.environ, **PERSON, GIT_COMMITTER_DATE='2026-12-07T03:00:00+00:00')
                z.run(tmp, ['tag', '-a', '-m', 'xm annotated', r['ref'], sha], env=tenv)
            else:
                z.run(tmp, ['tag', r['ref'], sha])
        if r.get('ff'):
            e['remote'] = {r['ref']: a}
        refs.append(e)
    shutil.copytree(tmp, bdir)
    shutil.rmtree(tmp, ignore_errors=True)
    m = {'name': name, 'base': spec['base'], 'base_sha': a, 'refs': refs}
    json.dump(m, open(os.path.join(od(name), 'xm-meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return bdir, m


def full(r):
    return ('refs/tags/' if r['kind'] == 'tag' else 'refs/heads/') + r['ref']


def pub(name):
    bdir, m = build(name)
    allrefs = ['refs/heads/' + m['base']] + [full(r) for r in m['refs']]
    u.delete(bdir, *allrefs)
    u.push(bdir, f'{m["base_sha"]}:refs/heads/{m["base"]}')
    time.sleep(5)
    for r in m['refs']:
        if r.get('ff'):
            u.push(bdir, f'{m["base_sha"]}:{full(r)}')
            time.sleep(3)
    for r in m['refs']:
        src = full(r) if r['kind'] == 'tag' else r['sha']
        u.push(bdir, f'{src}:{full(r)}')
        r['pushed'] = time.time()
        print('pushed', r['ref'], r['sha'][:10], flush=True)
        time.sleep(4)
    json.dump(m, open(os.path.join(od(name), 'xm-meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def meta(name):
    return json.load(open(os.path.join(od(name), 'xm-meta.json'), encoding='utf-8'))


def api(path):
    for attempt in range(5):
        p = subprocess.run(['gh', 'api', path], capture_output=True, text=True, encoding='utf-8')
        if p.returncode == 0:
            return json.loads(p.stdout)
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(p.stderr)


def runs_of(sha):
    out, page = [], 1
    while True:
        j = api(f'repos/{d.REPO}/actions/runs?head_sha={sha}&per_page=100&page={page}')
        out += j['workflow_runs']
        if len(j['workflow_runs']) < 100:
            return out
        page += 1


def gh(name, settle=90, limit=2400):
    m = meta(name)
    t0 = time.time()
    last, stable_since = None, time.time()
    while True:
        res = {}
        for r in m['refs']:
            res[r['ref']] = runs_of(r['sha'])
        sig = [(k, len(v), sum(x['status'] == 'completed' for x in v)) for k, v in res.items()]
        done = all(x['status'] == 'completed' for v in res.values() for x in v)
        if sig != last:
            last, stable_since = sig, time.time()
        if done and time.time() - stable_since > settle and time.time() - max(r.get('pushed', 0) for r in m['refs']) > 120:
            break
        if time.time() - t0 > limit:
            print('gh: time limit; incomplete', flush=True)
            break
        time.sleep(20)
    out = {}
    for ref, runs in res.items():
        o = {}
        for x in runs:
            f = os.path.basename(x['path'])
            jobs = None
            if x['conclusion'] in ('failure', 'startup_failure') or x['conclusion'] is None:
                jobs = api(f'repos/{d.REPO}/actions/runs/{x["id"]}/jobs')['total_count']
            st = 'refused' if (x['conclusion'] in ('failure', 'startup_failure') and jobs == 0) else 'ran'
            o[f] = {'state': st, 'url': x['html_url'], 'event': x['event'], 'head_branch': x['head_branch'],
                    'conclusion': x['conclusion'], 'name': x['name']}
        out[ref] = o
    json.dump(out, open(os.path.join(od(name), 'xm-gh.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('gh', name, {k: len(v) for k, v in out.items()}, flush=True)


def win(name, extra=()):
    o = od(name)
    subprocess.run([sys.executable, os.path.join(HERE, 'xm_plan.py'), os.path.join(o, 'build'), os.path.join(o, 'xm-meta.json'),
                    os.path.join(o, 'xm-windows.json'), os.path.join(o, 'work-win'), 'lci', *extra], check=True)


def wsl(name, extra=()):
    o = od(name)
    wp = d.wsl_path
    args = ' '.join("'" + x + "'" for x in extra)
    cmd = (f'export PATH={d.LINUX_PATH}; mkdir -p /tmp/xm-work; '
           f"python3 '{wp(os.path.join(HERE, 'xm_plan.py'))}' '{wp(os.path.join(o, 'build'))}' "
           f"'{wp(os.path.join(o, 'xm-meta.json'))}' '{wp(os.path.join(o, 'xm-linux.json'))}' /tmp/xm-work/{name} lci {args}")
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '/tmp', '-e', 'bash', '-c', cmd], check=True, env=env)


def lci_state(x, f):
    if f in x.get('refused', {}):
        return 'refused'
    w = x.get('wf', {}).get(f)
    if w is None:
        return 'absent'
    return 'skip' if w['filter'] == 'no-match' else 'run'


def cmp(name):
    o = od(name)
    m = meta(name)
    g = json.load(open(os.path.join(o, 'xm-gh.json'), encoding='utf-8'))
    sides = {}
    for s in ('windows', 'linux'):
        p = os.path.join(o, f'xm-{s}.json')
        if os.path.exists(p):
            sides[s] = json.load(open(p, encoding='utf-8'))
    files = sorted(f for f in os.listdir(os.path.join(ROOT, 'fixtures', name, '.github', 'workflows')))
    lines = [f'# {name}', '']
    nd = 0
    for r in m['refs']:
        ref = r['ref']
        gr = g.get(ref, {})
        if 'ctl.yml' not in gr:
            lines.append(f'- {ref}: NO CONTROL RUN on GitHub; push discarded')
            continue
        url = gr['ctl.yml']['url']
        lines.append(f'## {r["kind"]} `{ref}` sha {r["sha"][:10]} (ctl {url})')
        for s, x in sides.items():
            lines.append(f'- {s} git: {json.dumps((x.get(ref) or {}).get("git"), ensure_ascii=False)}')
        for f in files:
            gs = gr.get(f, {}).get('state', 'none')
            row = []
            for s, x in sides.items():
                ls = lci_state(x.get(ref, {}), f)
                ok = (gs == 'ran' and ls == 'run') or (gs == 'none' and ls == 'skip') or (gs == 'refused' and ls == 'refused')
                if not ok:
                    w = x.get(ref, {}).get('wf', {}).get(f, {})
                    row.append(f'{s}={ls} {w.get("filter", "")} {w.get("notes") or x.get(ref, {}).get("refused", {}).get(f, "")}')
            if row:
                nd += 1
                lines.append(f'- `{f}` GitHub={gs} {gr.get(f, {}).get("url", "")} | ' + ' | '.join(row))
        lines.append('')
    lines.insert(1, f'diffs: {nd}')
    open(os.path.join(o, 'xm-report.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(name, 'diffs', nd)


def clean(name):
    m = meta(name)
    tmp = os.path.join(od(name), 'build')
    refs = ['refs/heads/' + m['base']] + [full(r) for r in m['refs']]
    u.delete(tmp, *refs)
    left = subprocess.run(['git', 'ls-remote', d.URL], capture_output=True, text=True, encoding='utf-8').stdout
    print('left:', [ln for ln in left.splitlines() if '/xm-' in ln])


def run_all(names):
    import concurrent.futures as cf
    for n in names:
        pub(n)
    with cf.ThreadPoolExecutor(3) as ex:
        futs = [ex.submit(f, n) for n in names for f in (win, wsl, gh)]
        for f in futs:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e, flush=True)
    for n in names:
        cmp(n)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'pub': pub, 'gh': gh, 'win': win, 'wsl': wsl, 'cmp': cmp, 'clean': clean, 'build': build}[cmd](n)
