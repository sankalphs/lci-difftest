#!/usr/bin/env python3
"""zt: what lci does with non-push events (Windows: python, WSL: python3).

Usage: zt_lci.py <work tree> <events dir> <out.json>
For each event name and each collected payload (<events dir>/<run id>.event.json with <run id>.json),
runs `lci plan --json --event <name>` and `lci plan --json --event-file <payload>` in the work tree and
records exit code, ok, error.code/message, and (when ok) the event and the workflows with their status.
"""
import glob, json, os, subprocess, sys

LCI = os.environ.get('LCI', 'lci')
EVENTS = ['release', 'create', 'delete', 'issues', 'issue_comment', 'label', 'milestone', 'pull_request_review', 'watch']


def plan(work, args):
    p = subprocess.run([LCI, 'plan', '--json'] + args, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = {'args': args, 'exit': p.returncode}
    try:
        d = json.loads(p.stdout)
    except Exception:
        out['raw'] = (p.stdout + p.stderr)[-600:]
        return out
    out['ok'] = d.get('ok')
    if d.get('error'):
        out['code'] = d['error'].get('code')
        out['message'] = d['error'].get('message')
    r = d.get('result') or {}
    if r:
        out['event'] = r.get('event')
        out['workflows'] = [(w.get('file'), w.get('status'), w.get('reason')) for w in r.get('workflows', [])]
    return out


def main():
    work, evdir, dest = sys.argv[1:4]
    res = {'version': subprocess.run([LCI, 'version'], capture_output=True, text=True).stdout.strip(), 'by_event': [], 'by_file': []}
    for ev in EVENTS:
        res['by_event'].append(plan(work, ['--event', ev]))
    for f in sorted(glob.glob(os.path.join(evdir, '*.event.json'))):
        rid = os.path.basename(f).split('.')[0]
        meta = json.load(open(os.path.join(evdir, rid + '.json'), encoding='utf-8'))
        o = plan(work, ['--event-file', os.path.abspath(f)])
        o['run'] = rid
        o['gh_event'] = meta['run']['event']
        o['gh_action'] = meta['markers'].get('action', '')
        res['by_file'].append(o)
    json.dump(res, open(dest, 'w', encoding='utf-8'), indent=1)
    for o in res['by_event']:
        print('EVENT', o['args'][1], o['exit'], o.get('code'), (o.get('message') or '')[:140])
    for o in res['by_file']:
        print('FILE', o['run'], o['gh_event'], o['gh_action'], o['exit'], o.get('code'), (o.get('message') or '')[:120], o.get('workflows', ''))


if __name__ == '__main__':
    main()
