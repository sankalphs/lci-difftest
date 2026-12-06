#!/usr/bin/env python3
"""Publish zl-* fixtures (path filter tests) as a commit graph built with index-only git ops,
then run them as difftest.py (lci with U_BEFORE through u_local.py, as u_pub.py).

Usage (from D:\\Coding\\lci-difftest): python harness/zl_pub.py all <fixture>...
    python harness/zl_pub.py publish|win|linux|gh|compare <fixture>...

fixtures/<name>/zl.json:
  {"commits": [{"id": "A", "parents": [], "src": true, "msg": "...", "date": "ISO", "ops": [...]}, ...],
   "pre": [["A", "{b}"], ...],   # pushes before the measured one, in order ({b} = fx/<name>)
   "tip": "B",                    # pushed (forced) to fx/<name>: the measured push
   "before": "A"}                 # remote tip that lci sees (origin/fx/<name>), or null for a new branch
  src: start from the fixture files (workflows) + a nonce file; else from the first parent's tree.
  ops: ["w", path, text] ["x", path, text] ["rm", path] ["mv", old, new] ["chmod", path]
       ["ln", path, target] ["sub", path, sha] ["bin", path, hex] ["many", fmt, n, text]
Index-only: names that Windows cannot hold never touch a work tree here.
"""
import json, os, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as d  # noqa: E402
import u_pub as u  # noqa: E402

Z40 = '0' * 40
P = ('difftest', 'difftest@example.invalid')


def zcfg(name):
    return json.load(open(os.path.join(d.ROOT, 'fixtures', name, 'zl.json'), encoding='utf-8'))


def run(tmp, args, inp=None, env=None):
    p = subprocess.run(['git', '-C', tmp] + args, input=inp, capture_output=True, env=env)
    if p.returncode:
        raise RuntimeError(' '.join(args) + ': ' + p.stderr.decode('utf-8', 'replace'))
    return p.stdout


def blob(tmp, data, cache):
    if isinstance(data, str):
        data = data.encode('utf-8')
    if data not in cache:
        cache[data] = run(tmp, ['hash-object', '-w', '--stdin'], inp=data).decode().strip()
    return cache[data]


def entry(tmp, path, env):
    out = run(tmp, ['ls-files', '-s', '-z', '--', path], env=env).decode('utf-8')
    head = out.split('\t', 1)[0].split()
    if not head:
        raise RuntimeError('no index entry ' + path)
    return head[0], head[1]


def apply(tmp, ops, env, cache):
    for op in ops:
        k = op[0]
        lines = []
        if k in ('w', 'x'):
            lines.append(f"{'100755' if k == 'x' else '100644'} {blob(tmp, op[2], cache)}\t{op[1]}")
        elif k == 'bin':
            lines.append(f'100644 {blob(tmp, bytes.fromhex(op[2]), cache)}\t{op[1]}')
        elif k == 'rm':
            lines.append(f'0 {Z40}\t{op[1]}')
        elif k == 'mv':
            mode, sha = entry(tmp, op[1], env)
            lines += [f'0 {Z40}\t{op[1]}', f'{mode} {sha}\t{op[2]}']
        elif k == 'chmod':
            mode, sha = entry(tmp, op[1], env)
            lines.append(f"{'100644' if mode == '100755' else '100755'} {sha}\t{op[1]}")
        elif k == 'ln':
            lines.append(f'120000 {blob(tmp, op[2], cache)}\t{op[1]}')
        elif k == 'sub':
            lines.append(f'160000 {op[2]}\t{op[1]}')
        elif k == 'many':
            b = blob(tmp, op[3], cache)
            lines += [f'100644 {b}\t{op[1].format(i)}' for i in range(op[2])]
        else:
            raise RuntimeError('bad op ' + k)
        run(tmp, ['update-index', '--index-info'], inp=('\n'.join(lines) + '\n').encode('utf-8'), env=env)


def build(name, spec):
    b = 'fx/' + name
    tmp = u.new_repo(b)
    u.copy_src(tmp, name)
    os.remove(os.path.join(tmp, 'zl.json')) if os.path.exists(os.path.join(tmp, 'zl.json')) else None
    u.write(tmp, 'nonce.txt', f'{name} {time.time()}\n')  # fresh SHAs on every publish
    run(tmp, ['add', '-A'])
    src_tree = run(tmp, ['write-tree']).decode().strip()
    idx = os.path.join(tmp, '.git', 'zl-index')
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    cache, shas = {}, {}
    for c in spec['commits']:
        if os.path.exists(idx):
            os.remove(idx)
        if c.get('src'):
            run(tmp, ['read-tree', src_tree], env=env)
        elif c.get('parents'):
            run(tmp, ['read-tree', shas[c['parents'][0]] + '^{tree}'], env=env)
        apply(tmp, c.get('ops', []), env, cache)
        tree = run(tmp, ['write-tree'], env=env).decode().strip()
        date = c.get('date', '2026-03-04T05:06:07+00:00')
        cenv = dict(os.environ, GIT_AUTHOR_NAME=P[0], GIT_AUTHOR_EMAIL=P[1], GIT_AUTHOR_DATE=date,
                    GIT_COMMITTER_NAME=P[0], GIT_COMMITTER_EMAIL=P[1], GIT_COMMITTER_DATE=date)
        args = ['commit-tree', tree]
        for p in c.get('parents', []):
            args += ['-p', shas[p]]
        args += ['-m', c.get('msg', c['id'])]
        shas[c['id']] = run(tmp, args, env=cenv).decode().strip()
    return tmp, shas


def publish(name):
    spec = zcfg(name)
    b = 'fx/' + name
    tmp, shas = build(name, spec)
    refs = {b} | {br.replace('{b}', b) for _, br in spec.get('pre', [])}
    u.delete(tmp, *sorted(refs))
    for cid, br in spec.get('pre', []):
        u.push(tmp, f'{shas[cid]}:refs/heads/{br.replace("{b}", b)}')
        time.sleep(5)
    sha = shas[spec['tip']]
    u.push(tmp, f'{sha}:refs/heads/{b}')
    shutil.rmtree(tmp, ignore_errors=True)
    before = shas[spec['before']] if spec.get('before') else None
    m = {'name': name, 'branch': b, 'sha': sha, 'pushed': time.time(), 'u': {'before': before, 'shas': shas}}
    json.dump(m, open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, sha[:10], json.dumps(shas))


def run_all(names):
    import concurrent.futures as cf
    for n in names:
        publish(n)
    with cf.ThreadPoolExecutor(4) as ex:
        futs = [ex.submit(f, n) for n in names for f in (u.win, u.linux, d.gh)]
        for f in futs:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e)
    for n in names:
        d.compare(n)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'publish': publish, 'gh': d.gh, 'win': u.win, 'linux': u.linux, 'compare': d.compare}[cmd](n)
