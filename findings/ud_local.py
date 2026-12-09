#!/usr/bin/env python3
"""UD helper: run lci in ONE persistent clone (no --no-cache unless asked), so the leg cache and the
remote actions cache (private LCI_ACTIONS_DIR) carry over between rounds. Windows (python) and WSL (python3).

Usage: ud_local.py <work> <branch> <out.json> <actions_dir> [--fresh] [lci args...]
--fresh: delete <work> first (new clone, so no leg cache). The branch is unpushed (no upstream,
no origin/<branch>), as harness/local.py.
Writes <out.json>: ok, exit, remote[], legs {name: {status, mode, cached_from, markers}}, gaps;
and <out.json>.raw.json (the envelope).
"""
import json, os, re, shutil, subprocess, sys, time

URL = 'https://github.com/sankalphs/lci-difftest.git'
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')


def rmtree(p):
    def _rw(func, path, _exc):
        try:
            os.chmod(path, 0o700)
            func(path)
        except OSError:
            pass
    if os.path.exists(p):
        shutil.rmtree(p, onerror=_rw)


def main():
    work, branch, out, actions = sys.argv[1:5]
    extra = sys.argv[5:]
    work, out, actions = (os.path.expanduser(x) for x in (work, out, actions))
    if '--fresh' in extra:
        extra.remove('--fresh')
        rmtree(work)
    if not os.path.isdir(os.path.join(work, '.git')):
        os.makedirs(os.path.dirname(work), exist_ok=True)
        subprocess.run(['git', '-c', 'http.postBuffer=1048576', 'clone', '-q', '--branch', branch, URL, work], check=True)
        g = ['git', '-C', work]
        subprocess.run(g + ['branch', '--unset-upstream'], capture_output=True)
        subprocess.run(g + ['update-ref', '-d', 'refs/remotes/origin/' + branch], capture_output=True)
    os.makedirs(actions, exist_ok=True)
    # The host's global http.postBuffer (1 GB) makes parallel git ls-remote fail with "Out of memory";
    # UD_POSTBUFFER sets it for lci's git (default 1 MiB).
    env = dict(os.environ, LCI_ACTIONS_DIR=actions, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer',
               GIT_CONFIG_VALUE_0=os.environ.get('UD_POSTBUFFER', '1048576'))
    if os.environ.get('UD_GITCFG'):  # key=value: one extra git config for lci's git (fault injection)
        k, v = os.environ['UD_GITCFG'].split('=', 1)
        env.update(GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_1=k, GIT_CONFIG_VALUE_1=v)
    cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict'] + extra
    t0 = time.time()
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    secs = round(time.time() - t0, 1)
    res = {'exit': p.returncode, 'seconds': secs, 'cmd': cmd, 'legs': {}, 'remote': [], 'gaps': []}
    try:
        envl = json.loads(p.stdout)
    except Exception:
        res['error'] = 'bad json: ' + p.stdout[-800:] + p.stderr[-800:]
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        print('ud_local: bad json', p.returncode)
        return
    json.dump(envl, open(out + '.raw.json', 'w', encoding='utf-8'), indent=1)
    r = envl.get('result') or {}
    res['error'] = envl.get('error')
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['ok'] = r.get('ok', full.get('ok'))
    res['remote'] = full.get('remote', r.get('remote', []))
    res['gaps'] = full.get('gaps', r.get('gaps', []))
    for job in full.get('jobs', r.get('jobs', [])):
        legs = job.get('legs') or []
        if not legs:
            res['legs'][job['key'] + '#' + str(job.get('name'))] = {'status': job.get('status'), 'reason': job.get('reason', '')}
        for leg in legs:
            marks, steps = {}, []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), st.get('conclusion') or st.get('status'), st.get('mode'), st.get('reason', ''),
                              (st.get('error') or '')[:300]])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                        m = MARK.match(line.rstrip('\r'))
                        if m:
                            marks[m.group(1)] = m.group(2)
            res['legs'][job['key'] + '#' + leg.get('name', job['id'])] = {
                'status': leg.get('status'), 'mode': leg.get('mode'), 'cached_from': leg.get('cached_from'),
                'reason': leg.get('reason', ''), 'error': (leg.get('error') or '')[:300], 'steps': steps, 'markers': marks}
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
    print('ud_local: exit', p.returncode, 'ok', res['ok'], secs, 's')


if __name__ == '__main__':
    main()
