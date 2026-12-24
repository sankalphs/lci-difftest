#!/usr/bin/env python3
"""Compare the attempts of a run: GitHub ("re-run failed jobs") against `lci run --rerun last --failed`.

mk_rerun.py gh <fixture> <attempt>     jobs, attempts and DIFF markers of one GitHub attempt (reads out/<fixture>/gh.json)
mk_rerun.py again <fixture>            POST rerun-failed-jobs of that run
mk_rerun.py all <fixture>              POST rerun (all jobs)
mk_rerun.py lci < envelope.json        the same table for an `lci run --json` answer
"""
import json, os, re, subprocess, sys
R = 'sankalphs/lci-difftest'
MARK = re.compile(r'(?:^|Z )(DIFF::\S+?=.*|SEED .*)$', re.M)
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api(*a):
    return subprocess.run(['gh', 'api', *a], capture_output=True, text=True, check=True).stdout


def show(rows):
    for name, concl, extra, marks in sorted(rows):
        print('%-22s %-10s %-16s %s' % (name, concl, extra, ' | '.join(m.replace('DIFF::', '') for m in marks)))


def runs(fx):
    sha = subprocess.run(['git', 'ls-remote', 'https://github.com/%s.git' % R, 'refs/heads/fx/' + fx], capture_output=True, text=True).stdout.split()[0]
    return [r for r in json.loads(api('repos/%s/actions/runs?head_sha=%s' % (R, sha)))['workflow_runs']]


cmd = sys.argv[1]
if cmd == 'gh':
    for r in runs(sys.argv[2]):
        n = int(sys.argv[3])
        if r['run_attempt'] < n:
            continue
        print(r['html_url'], r['name'], 'attempt', n, 'of', r['run_attempt'], r['status'], r['conclusion'])
        rows = []
        for j in json.loads(api('repos/%s/actions/runs/%s/attempts/%d/jobs?per_page=100' % (R, r['id'], n)))['jobs']:
            log = ''
            if j['conclusion'] not in ('skipped', None):
                try:
                    log = api('repos/%s/actions/jobs/%s/logs' % (R, j['id']))
                except subprocess.CalledProcessError:
                    log = ''
            rows.append((j['name'], j['conclusion'] or j['status'], 'ran in %s' % j['run_attempt'], MARK.findall(log.replace('\r', ''))))
        show(rows)
elif cmd == 'all':  # re-run all jobs
    for r in runs(sys.argv[2]):
        print(api('-X', 'POST', 'repos/%s/actions/runs/%s/rerun' % (R, r['id'])), r['html_url'])
elif cmd == 'again':
    for r in runs(sys.argv[2]):
        if r['conclusion'] == 'failure':
            print(api('-X', 'POST', 'repos/%s/actions/runs/%s/rerun-failed-jobs' % (R, r['id'])), r['html_url'])
else:
    r = json.load(sys.stdin)['result']
    f = json.load(open(os.path.join(r['log_dir'], 'result.json')))
    print('workflow_runs', [(w['run_number'], w['run_attempt']) for w in r['workflow_runs']], 'warnings', r['warnings'])
    rows = []
    for j in f['jobs']:
        for l in j.get('legs') or [{'name': j.get('name') or j['id'], 'status': j['status'], 'reason': j.get('reason')}]:
            marks = []
            for s in l.get('steps') or []:
                p = os.path.join(r['log_dir'], s.get('log') or '-')
                if os.path.isfile(p):
                    marks += MARK.findall(open(p, errors='replace').read())
            rows.append((l['name'], l['status'], l.get('reason') or '', marks))
    show(rows)
