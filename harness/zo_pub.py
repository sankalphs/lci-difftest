#!/usr/bin/env python3
"""Pull request filter difftest (prefix zo): commit graphs (zl_pub.build), a real PR, activities, then
lci replays of the LAST activity with the real webhook payload (captured by ctl.yml as a PAYLOAD:: line).

Usage (from D:\\Coding\\lci-difftest):
  zo_pub.py all <fixture>...      publish (PR + steps), collect GitHub runs, lci legs, compare
  zo_pub.py publish|collect|local|compare|cleanup <fixture>...
fixtures/<name>/zl.json: zl_pub commits + "base"/"head" (initial tips), "draft", "pre": [[id, branch]],
  "steps": [["base", id] | ["head", id] | ["ready"] | ["draft"] | ["title", t] | ["label", l] | ["retarget", br]
            | ["close"] | ["reopen"]]   ({b} = fx/<name>)
Outputs: out/<name>/zo_state.json, gh_runs.json (all runs of the PR, both events), payload-<action>.json;
  out/<name>--ef (windows+linux: lci run --event-file <real payload of the last activity>),
  out/<name>--pr (windows: lci run --pr <n>); each with gh.json = the pull_request runs of the last activity.
"""
import json, os, re, shutil, subprocess, sys, time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as D  # noqa: E402
import u_pub as U  # noqa: E402
import zl_pub as Z  # noqa: E402

REPO, URL, ROOT = D.REPO, D.URL, D.ROOT
_cfg = D.cfg
D.cfg = lambda name: _cfg(name.split('--')[0])
PAY = re.compile(r'^PAYLOAD::(\{.*\})$')


def st_path(name):
    return os.path.join(D.out_dir(name), 'zo_state.json')


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def gh(*a):
    return D.sh(['gh'] + list(a))


def publish(name):
    spec = Z.zcfg(name)
    b = 'fx/' + name
    base_b = b + '-base'
    for num in json.loads(gh('pr', 'list', '-R', REPO, '--head', b, '--state', 'open', '--json', 'number')):
        gh('pr', 'close', '-R', REPO, str(num['number']))
    tmp, shas = Z.build(name, spec)
    pre = [(cid, br.replace('{b}', b)) for cid, br in spec.get('pre', [])]
    U.delete(tmp, b, base_b, *[br for _, br in pre])
    t0 = time.time() - 5
    for cid, br in pre:
        U.push(tmp, f'{shas[cid]}:refs/heads/{br}')
    U.push(tmp, f'{shas[spec["base"]]}:refs/heads/{base_b}')
    U.push(tmp, f'{shas[spec["head"]]}:refs/heads/{b}')
    time.sleep(3)
    cmd = ['pr', 'create', '-R', REPO, '--base', base_b, '--head', b, '--title', 'difftest ' + name, '--body', 'difftest ' + name]
    if spec.get('draft'):
        cmd.append('--draft')
    url = gh(*cmd).strip().splitlines()[-1]
    n = int(url.rstrip('/').split('/')[-1])
    st = {'name': name, 'base': base_b, 'head': b, 'number': n, 'url': url, 'shas': shas, 't0': t0,
          'head_sha': shas[spec['head']], 'steps': [{'step': ['opened'], 't': time.time()}]}
    print('published', name, 'PR', n, url, flush=True)
    for step in spec.get('steps', []):
        time.sleep(45)  # distinct activities
        k = step[0]
        if k == 'base':
            U.push(tmp, f'{shas[step[1]]}:refs/heads/{base_b}')
        elif k == 'head':
            U.push(tmp, f'{shas[step[1]]}:refs/heads/{b}')
            st['head_sha'] = shas[step[1]]
        elif k == 'ready':
            gh('pr', 'ready', '-R', REPO, str(n))
        elif k == 'draft':
            gh('pr', 'ready', '--undo', '-R', REPO, str(n))
        elif k == 'title':
            gh('pr', 'edit', '-R', REPO, str(n), '--title', step[1])
        elif k == 'label':
            subprocess.run(['gh', 'label', 'create', step[1], '-R', REPO, '--force'], capture_output=True)
            gh('pr', 'edit', '-R', REPO, str(n), '--add-label', step[1])
        elif k == 'retarget':
            gh('pr', 'edit', '-R', REPO, str(n), '--base', step[1].replace('{b}', b))
        elif k == 'close':
            gh('pr', 'close', '-R', REPO, str(n))
        elif k == 'reopen':
            gh('pr', 'reopen', '-R', REPO, str(n))
        st['steps'].append({'step': step, 't': time.time()})
        print(name, 'step', step, flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump(st, open(st_path(name), 'w'), indent=1)


def collect(name, settle=90, timeout=1800):
    st = json.load(open(st_path(name)))
    last = st['steps'][-1]['t']
    t0 = time.time()
    while True:
        runs = []
        for ev in ('pull_request', 'pull_request_target'):
            rs = D.api(f'repos/{REPO}/actions/runs?event={ev}&created=>={iso(st["t0"])}&per_page=100')['workflow_runs']
            runs += [r for r in rs if r['head_branch'] in (st['head'], st['base']) or
                     any(p.get('number') == st['number'] for p in r.get('pull_requests') or [])]
        done = all(r['status'] == 'completed' for r in runs)
        if (done and time.time() - last > settle) or time.time() - t0 > timeout:
            break
        time.sleep(20)
    out = []
    for r in sorted(runs, key=lambda r: r['created_at']):
        rr = {'id': r['id'], 'path': os.path.basename(r['path']), 'event': r['event'], 'head_sha': r['head_sha'],
              'head_branch': r['head_branch'], 'conclusion': r['conclusion'], 'url': r['html_url'],
              'created': r['created_at'], 'jobs': {}, 'payload': None}
        for j in D.api(f'repos/{REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest')['jobs']:
            log = ''
            if j.get('conclusion') not in ('skipped', None):
                try:
                    log = D.sh(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'])
                except subprocess.CalledProcessError:
                    pass
            marks, codes = {}, []
            for line in log.splitlines():
                line = D.TS.sub('', line.rstrip('\r'))
                mm = D.MARK.match(line)
                if mm:
                    marks[mm.group(1)] = mm.group(2)
                pm = PAY.match(line)
                if pm and rr['payload'] is None:
                    rr['payload'] = json.loads(pm.group(1))
                ee = D.EXIT.search(line)
                if ee:
                    codes.append(int(ee.group(1)))
            rr['jobs'][j['name']] = {'conclusion': j['conclusion'], 'os': D.job_os(j.get('labels') or []),
                                     'labels': j.get('labels'), 'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []],
                                     'markers': marks, 'exit_codes': codes, 'url': j['html_url']}
        rr['action'] = next((v['markers'].get('action') for v in rr['jobs'].values() if 'action' in v['markers']), None)
        out.append(rr)
    json.dump(out, open(os.path.join(D.out_dir(name), 'gh_runs.json'), 'w', encoding='utf-8'), indent=1)
    try:
        files = D.api(f'repos/{REPO}/pulls/{st["number"]}/files?per_page=100')
        st['pr_files'] = [f['filename'] for f in files][:50]
        st['pr_api'] = D.api(f'repos/{REPO}/pulls/{st["number"]}')
    except Exception as e:
        print('files', e)
    json.dump(st, open(st_path(name), 'w'), indent=1)
    for rr in out:
        print(f"  {rr['event']:20} {rr['path']:22} action={rr['action']} head={rr['head_sha'][:8]} {rr['conclusion']} jobs={len(rr['jobs'])}")
    return out


def measured(name):
    """The pull_request runs of the last activity: action of the last step, head sha of the end state."""
    st = json.load(open(st_path(name)))
    runs = json.load(open(os.path.join(D.out_dir(name), 'gh_runs.json'), encoding='utf-8'))
    last = st['steps'][-1]['t']
    sel = [r for r in runs if r['event'] == 'pull_request' and r['head_sha'] == st['head_sha']
           and datetime.strptime(r['created'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp() >= last - 30]
    return st, sel


def local(name):
    st, sel = measured(name)
    res = {'runs': [], 'jobs': {}}
    payload = None
    for r in sel:
        res['runs'].append({'id': r['id'], 'path': r['path'], 'conclusion': r['conclusion'], 'url': r['url']})
        for jn, j in r['jobs'].items():
            res['jobs'][r['path'] + '/' + jn] = j
        if r['path'] == 'ctl.yml' and r['payload']:
            payload = r['payload']
    if payload is None:
        print('no ctl payload for the last activity of', name)
        return
    merge = payload['pull_request'].get('merge_commit_sha')
    sha = next((j['markers'].get('sha') for r in sel if r['path'] == 'ctl.yml' for j in r['jobs'].values() if j['markers'].get('sha')), None)
    print(name, 'payload action', payload.get('action'), 'payload merge_commit_sha', merge, 'github.sha', sha)
    for v in ('--ef', '--pr', '--efraw'):
        json.dump(res, open(os.path.join(D.out_dir(name + v), 'gh.json'), 'w', encoding='utf-8'), indent=1)
    raw = os.path.join(D.out_dir(name + '--efraw'), 'event.json')
    json.dump(payload, open(raw, 'w', encoding='utf-8'))
    # --ef: the real payload with merge_commit_sha = github.sha (the webhook keeps the previous merge commit).
    fixed = json.loads(json.dumps(payload))
    fixed['pull_request']['merge_commit_sha'] = sha
    ev = os.path.join(D.out_dir(name + '--ef'), 'event.json')
    json.dump(fixed, open(ev, 'w', encoding='utf-8'))
    pst = {'head': st['head'], 'h2': st['head_sha'], 'merge': sha, 'number': st['number']}
    script = os.path.join(ROOT, 'harness', 'zo_local.py')
    winenv = dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
    legs = [('win', 'ef', os.path.join(D.out_dir(name + '--ef'), 'windows.json'), [ev]),
            ('linux', 'ef', os.path.join(D.out_dir(name + '--ef'), 'linux.json'), [D.wsl_path(ev)])]
    if merge != sha:
        legs.insert(0, ('win', 'ef', os.path.join(D.out_dir(name + '--efraw'), 'windows.json'), [raw]))
    if payload.get('action') == 'synchronize':
        legs.append(('win', 'pr', os.path.join(D.out_dir(name + '--pr'), 'windows.json'), []))
    for host, mode, out, extra in legs:
        args = [URL, pst['head'], pst['h2'], pst['merge'], str(pst['number'])]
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
            print('ERROR', name, host, mode, e)


def compare(name):
    for v in ('--ef', '--pr', '--efraw'):
        if os.path.exists(os.path.join(D.out_dir(name + v), 'windows.json')):
            D.compare(name + v)


def cleanup(name):
    st = json.load(open(st_path(name)))
    subprocess.run(['gh', 'pr', 'close', '-R', REPO, str(st['number'])], capture_output=True)
    spec = Z.zcfg(name)
    for br in [st['head'], st['base']] + [b.replace('{b}', st['head']) for _, b in spec.get('pre', [])]:
        subprocess.run(['git', 'push', '-q', URL, '--delete', br], capture_output=True)
    print('cleaned', name)


def run_all(names):
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(4) as ex:
        for f in [ex.submit(publish, n) for n in names]:
            try:
                f.result()
            except Exception as e:
                print('ERROR publish', e)
    for n in names:
        try:
            collect(n)
            local(n)
            compare(n)
        except Exception as e:
            print('ERROR', n, e)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'publish': publish, 'collect': collect, 'local': local, 'compare': compare, 'cleanup': cleanup,
             'rest': lambda x: (collect(x), local(x), compare(x))}[cmd](n)
