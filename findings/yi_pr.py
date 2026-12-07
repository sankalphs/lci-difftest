#!/usr/bin/env python3
"""YI: closed pull requests (merge / squash / rebase / close without merge) vs lci replays.
Fixture: fixtures/<name>/zl.json (zl_pub commit graph) + "base", "head", "label",
  "steps": [["merge", "merge"|"squash"|"rebase"] | ["close"]].
Usage (from D:\\Coding\\lci-difftest):
  python findings/yi_pr.py all <fixture>...                 publish, collect, local, compare
  python findings/yi_pr.py publish|collect|local|compare|cleanup <fixture>...
Branches: head fx/<name>, base fx/<name>-base. State: out/<name>/zo_state.json (zo_pub.collect reads it).
Outputs per fixture (gh.json = the GitHub pull_request runs with action closed):
  out/<name>--closed      windows + linux: lci run --event-file <real closed payload>, detached at github.sha
  out/<name>--closedpr    windows: lci run --pr <n>, detached at github.sha
  out/<name>--closediso   windows: lci run --event-file <payload> --isolate, on the head branch
"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import difftest as D  # noqa: E402
import u_pub as U  # noqa: E402
import zl_pub as Z  # noqa: E402
import zo_pub as ZO  # noqa: E402

REPO, URL, ROOT = D.REPO, D.URL, D.ROOT


def gh(*a):
    for attempt in range(3):
        try:
            return D.sh(['gh'] + list(a))
        except subprocess.CalledProcessError as e:
            if attempt == 2:
                raise RuntimeError(e.stderr)
            time.sleep(10)


def publish(name):
    spec = Z.zcfg(name)
    b = 'fx/' + name
    base_b = b + '-base'
    for num in json.loads(gh('pr', 'list', '-R', REPO, '--head', b, '--state', 'open', '--json', 'number')):
        gh('pr', 'close', '-R', REPO, str(num['number']))
    tmp, shas = Z.build(name, spec)
    U.delete(tmp, b, base_b)
    t0 = time.time() - 5
    U.push(tmp, f'{shas[spec["base"]]}:refs/heads/{base_b}')
    U.push(tmp, f'{shas[spec["head"]]}:refs/heads/{b}')
    time.sleep(3)
    cmd = ['pr', 'create', '-R', REPO, '--base', base_b, '--head', b, '--title', 'difftest ' + name, '--body', 'difftest ' + name]
    if spec.get('label'):
        subprocess.run(['gh', 'label', 'create', spec['label'], '-R', REPO, '--force'], capture_output=True)
        cmd += ['--label', spec['label']]
    url = gh(*cmd).strip().splitlines()[-1]
    n = int(url.rstrip('/').split('/')[-1])
    st = {'name': name, 'base': base_b, 'head': b, 'number': n, 'url': url, 'shas': shas, 't0': t0,
          'head_sha': shas[spec['head']], 'steps': [{'step': ['opened'], 't': time.time()}]}
    print('published', name, 'PR', n, url, flush=True)
    for step in spec.get('steps', []):
        time.sleep(60)
        if step[0] == 'merge':
            gh('pr', 'merge', '-R', REPO, str(n), '--' + step[1])
        elif step[0] == 'close':
            gh('pr', 'close', '-R', REPO, str(n))
        st['steps'].append({'step': step, 't': time.time()})
        print(name, 'step', step, flush=True)
    time.sleep(5)
    st['pr_after'] = {k: v for k, v in D.api(f'repos/{REPO}/pulls/{n}').items()
                      if k in ('state', 'merged', 'merge_commit_sha', 'merged_at')}
    print(name, 'after', st['pr_after'], flush=True)
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump(st, open(ZO.st_path(name), 'w'), indent=1)


def local(name, legs_only=None):
    st = json.load(open(ZO.st_path(name)))
    runs = json.load(open(os.path.join(D.out_dir(name), 'gh_runs.json'), encoding='utf-8'))
    sel = [r for r in runs if r['event'] == 'pull_request' and r['action'] == 'closed']
    res = {'runs': [], 'jobs': {}}
    payload, sha = None, None
    for r in sel:
        res['runs'].append({'id': r['id'], 'path': r['path'], 'conclusion': r['conclusion'], 'url': r['url']})
        for jn, j in r['jobs'].items():
            res['jobs'][r['path'] + '/' + jn] = j
        if r['path'] == 'ctl.yml':
            payload = payload or r['payload']
            sha = sha or next((j['markers'].get('sha') for j in r['jobs'].values() if j['markers'].get('sha')), None)
    if payload is None:
        print('no closed ctl payload for', name)
        return
    print(name, 'closed payload merged', payload['pull_request'].get('merged'), 'merge_commit_sha',
          payload['pull_request'].get('merge_commit_sha'), 'github.sha', sha, flush=True)
    # The payload is kept in the fixture folder: the reproduction works after the PR is closed.
    fx_ev = os.path.join(ROOT, 'fixtures', name, 'closed.event.json')
    json.dump(payload, open(fx_ev, 'w', encoding='utf-8'), indent=1)
    for v in ('--closed', '--closedpr', '--closediso'):
        json.dump(res, open(os.path.join(D.out_dir(name + v), 'gh.json'), 'w', encoding='utf-8'), indent=1)
    script = os.path.join(HERE, 'yi_local.py')
    winenv = dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
    legs = [('win', 'ef', name + '--closed', 'windows.json', [fx_ev]),
            ('linux', 'ef', name + '--closed', 'linux.json', [D.wsl_path(fx_ev)]),
            ('win', 'pr', name + '--closedpr', 'windows.json', []),
            ('win', 'efiso', name + '--closediso', 'windows.json', [fx_ev]),
            ('linux', 'efiso', name + '--closediso', 'linux.json', [D.wsl_path(fx_ev)]),
            ('win', 'planpr', name + '--closedpr', 'plan.json', [])]
    for host, mode, od, fn, extra in legs:
        if legs_only and f'{host}:{mode}' not in legs_only:
            continue
        out = os.path.join(D.out_dir(od), fn)
        args = [URL, st['head'], sha, str(st['number'])]
        try:
            if host == 'win':
                subprocess.run([sys.executable, script] + args + [out, mode] + extra, check=True, env=winenv)
            else:
                a = ' '.join("'" + x + "'" for x in args + [D.wsl_path(out), mode] + extra)
                cmd = (f'export PATH={D.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; cd ~; '
                       f"python3 '{D.wsl_path(script)}' {a}")
                subprocess.run(['wsl', '-d', D.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                               env=dict(os.environ, MSYS_NO_PATHCONV='1'))
            print('local', name, host, mode, 'done', flush=True)
        except Exception as e:
            print('ERROR', name, host, mode, e, flush=True)


def compare(name):
    for v in ('--closed', '--closedpr', '--closediso'):
        if os.path.exists(os.path.join(D.out_dir(name + v), 'windows.json')):
            D.compare(name + v)


def cleanup(name):
    st = json.load(open(ZO.st_path(name)))
    subprocess.run(['gh', 'pr', 'close', '-R', REPO, str(st['number'])], capture_output=True)
    for br in (st['head'], st['base']):
        subprocess.run(['git', 'push', '-q', URL, '--delete', br], capture_output=True)
    print('cleaned', name)


def run_all(names):
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(4) as ex:
        for f in [ex.submit(publish, n) for n in names]:
            try:
                f.result()
            except Exception as e:
                print('ERROR publish', e, flush=True)
    for n in names:
        try:
            ZO.collect(n)
            local(n)
            compare(n)
        except Exception as e:
            print('ERROR', n, e, flush=True)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    elif cmd == 'legs':  # legs <fixture> host:mode,...
        local(names[0], names[1].split(','))
    else:
        for n in names:
            {'publish': publish, 'collect': ZO.collect, 'local': local, 'compare': compare, 'cleanup': cleanup}[cmd](n)
