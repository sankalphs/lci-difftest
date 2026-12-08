"""WT workflow_run driver: local upstream run, then lci --workflow-run replay; prints downstream markers.

python wt_wr.py <workdir> <lci> [tag] [ghid...]
  workdir: a clone of fx/wt-wr (branch checked out). Runs:
    push run (A) -> --workflow-run A (B); with tag: --tag <tag> run (C) -> --workflow-run C (D);
    each ghid: --workflow-run <GitHub run id>.
Writes <workdir>/../wt_wr_<mode>.json and prints `mode job leg status markers`.
"""
import json, os, re, subprocess, sys

MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')


def run(work, lci, args):
    pol = os.environ.get('WT_POLICY', '')
    cmd = [lci, 'run', '--json', '--no-cache', '--parallel', '1'] + (['--os-policy', pol] if pol else []) + args
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        env = json.loads(p.stdout)
    except Exception:
        return {'cmd': args, 'exit': p.returncode, 'raw': (p.stdout + p.stderr)[-800:]}
    res = env.get('result') or {}
    out = {'cmd': args, 'exit': p.returncode, 'ok': env.get('ok'), 'error': env.get('error'),
           'run_id': res.get('run_id', ''), 'jobs': [], 'replay': res.get('replay'), 'warnings': res.get('warnings')}
    logdir = res.get('log_dir', '')
    for j in res.get('jobs', []):
        for leg in j.get('legs', []):
            marks = {}
            d = os.path.join(logdir, *j['key'].split('/'), str(leg['index'])) if logdir else ''
            if d and os.path.isdir(d):
                for f in sorted(os.listdir(d)):
                    if f.endswith('.log'):
                        with open(os.path.join(d, f), encoding='utf-8', errors='replace') as fh:
                            for line in fh:
                                m = MARK.match(line.rstrip('\r\n'))
                                if m:
                                    marks[m.group(1)] = m.group(2)
            out['jobs'].append({'job': j['key'], 'leg': leg['name'], 'status': leg['status'],
                                'reason': leg.get('reason', '') or j.get('reason', ''), 'marks': marks})
        if not j.get('legs'):
            out['jobs'].append({'job': j['key'], 'leg': '', 'status': j.get('status'), 'reason': j.get('reason', ''), 'marks': {}})
    return out


def show(mode, r):
    print(f"## {mode}: exit={r.get('exit')} ok={r.get('ok')} run={r.get('run_id')} err={(r.get('error') or {}).get('message', '') if isinstance(r.get('error'), dict) else r.get('raw', '')}")
    for j in r.get('jobs', []):
        print(f"{mode}\t{j['job']}\t{j['leg']}\t{j['status']}\t{j['reason']}\t" + ' '.join(f'{k}={v}' for k, v in sorted(j['marks'].items())))


def main():
    work, lci = sys.argv[1], sys.argv[2]
    tag = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].isdigit() else ''
    ghids = [a for a in sys.argv[3:] if a.isdigit()]
    allr = {}
    a = run(work, lci, [])
    allr['push'] = a; show('push', a)
    if a.get('run_id'):
        b = run(work, lci, ['--workflow-run', a['run_id']])
        allr['wr_push'] = b; show('wr_push', b)
    if tag:
        c = run(work, lci, ['--tag', tag])
        allr['tag'] = c; show('tag', c)
        if c.get('run_id'):
            d = run(work, lci, ['--workflow-run', c['run_id']])
            allr['wr_tag'] = d; show('wr_tag', d)
    for g in ghids:
        r = run(work, lci, ['--workflow-run', g])
        allr['gh_' + g] = r; show('gh_' + g, r)
    with open(os.path.join(os.path.dirname(os.path.abspath(work)), 'wt_wr_result.json'), 'w', encoding='utf-8') as f:
        json.dump(allr, f, indent=1)


if __name__ == '__main__':
    main()
