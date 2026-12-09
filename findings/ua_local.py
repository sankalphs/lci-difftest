#!/usr/bin/env python3
"""UA helper: run lci several times in ONE clone (no --no-cache), so duplicate-legs reuse and the
task cache can act. Runs on Windows (python) and in WSL (python3).

Usage: ua_local.py <spec.json>
spec: {"url", "branch", "work", "lci_args": [...], "tool_cache": null|path, "wipe_tool_cache": bool,
       "runs": [{"sha", "out", "env": {...}, "args": [...]}]}
Each run: checkout -B <branch> <sha>, no upstream, no origin/<branch> (unpushed, as local.py), then
`lci run --json --os-policy strict <lci_args> <args>`; writes <out> (local.py format + summary/warnings)
and <out>.raw.json (the lci envelope).
"""
import json, os, re, shutil, subprocess, sys

MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')


def norm_status(s):
    s = (s or '').lower()
    return {'passed': 'success', 'ok': 'success', 'failed': 'failure'}.get(s, s)


def markers_from(text):
    out = {}
    for line in text.splitlines():
        m = MARK.match(line.rstrip('\r'))
        if m:
            out[m.group(1)] = m.group(2)
    return out


def rmtree(p):
    def _rw(func, path, _exc):
        try:
            os.chmod(path, 0o700)
            func(path)
        except OSError:
            pass
    if os.path.exists(p):
        shutil.rmtree(p, onerror=_rw)


def convert(env, seconds, code, cmd, work):
    res = {'host': sys.platform, 'cmd': cmd, 'exit': code, 'seconds': seconds, 'work': work, 'jobs': {},
           'error': None, 'gaps': [], 'skipped_actions': []}
    if env.get('error'):
        res['error'] = env['error']
    r = env.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['gaps'] = full.get('gaps', r.get('gaps', []))
    res['skipped_actions'] = full.get('skipped', r.get('skipped', []))
    res['summary'] = full.get('summary', r.get('summary'))
    res['warnings'] = r.get('warnings') or full.get('warnings') or []
    res['parity'] = full.get('parity', r.get('parity'))
    res['ok'] = r.get('ok', full.get('ok'))
    for job in full.get('jobs', r.get('jobs', [])):
        wf = job['key'].split('/')[0]
        legs = job.get('legs') or []
        if not legs:
            res['jobs'][wf + '/' + (job.get('name') or job['id'])] = {
                'conclusion': norm_status(job.get('status')), 'reason': job.get('reason', ''),
                'steps': [], 'markers': {}, 'exit_codes': []}
            continue
        for leg in legs:
            steps, marks, codes = [], {}, []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), norm_status(st.get('conclusion') or st.get('status')), st.get('reason', '')])
                if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):
                    codes.append(st['exit_code'])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            res['jobs'][wf + '/' + leg.get('name', job['id'])] = {
                'conclusion': norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                'error': leg.get('error', ''), 'cached_from': leg.get('cached_from'), 'steps': steps,
                'markers': marks, 'exit_codes': codes, 'outputs': leg.get('outputs')}
    return res


def main():
    spec = json.load(open(sys.argv[1], encoding='utf-8'))
    work = os.path.expanduser(spec['work'])
    branch = spec['branch']
    rmtree(work)
    os.makedirs(os.path.dirname(work), exist_ok=True)
    subprocess.run(['git', '-c', 'http.postBuffer=1048576', 'clone', '-q', '--branch', branch, spec['url'], work], check=True)
    base_env = dict(os.environ)
    tc = spec.get('tool_cache')
    if tc:
        tc = os.path.expanduser(tc)
        if spec.get('wipe_tool_cache'):
            rmtree(tc)
        os.makedirs(tc, exist_ok=True)
        base_env['LCI_TOOL_CACHE'] = tc
    import time
    for run in spec['runs']:
        g = ['git', '-C', work]
        subprocess.run(g + ['checkout', '-q', '-B', branch, run['sha']], check=True)
        subprocess.run(g + ['reset', '-q', '--hard', run['sha']], check=True)
        subprocess.run(g + ['branch', '--unset-upstream'], capture_output=True)
        subprocess.run(g + ['update-ref', '-d', 'refs/remotes/origin/' + branch], capture_output=True)
        env = dict(base_env)
        for k, v in (run.get('env') or {}).items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
        cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict'] + spec.get('lci_args', []) + run.get('args', [])
        t0 = time.time()
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
        secs = round(time.time() - t0, 1)
        try:
            envl = json.loads(p.stdout)
        except Exception:
            res = {'exit': p.returncode, 'seconds': secs, 'jobs': {}, 'gaps': [],
                   'error': 'bad json: ' + p.stdout[-800:] + p.stderr[-800:]}
            json.dump(res, open(run['out'], 'w', encoding='utf-8'), indent=1)
            continue
        json.dump(envl, open(run['out'] + '.raw.json', 'w', encoding='utf-8'), indent=1)
        json.dump(convert(envl, secs, p.returncode, cmd, work), open(run['out'], 'w', encoding='utf-8'), indent=1)
        print('ran', run['sha'][:8], '->', run['out'], 'exit', p.returncode, secs, 's', flush=True)


if __name__ == '__main__':
    main()
