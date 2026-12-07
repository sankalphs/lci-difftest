#!/usr/bin/env python3
"""zt: collect the GitHub runs of the zt-events / zt-pr workflows (non-push events).

Usage (from D:\\Coding\\lci-difftest): python harness/zt_collect.py
Writes out/zt-events/<run id>.json ({run, markers, event}) and out/zt-events/<run id>.event.json
(the webhook payload from the EVENTJSON:: line), plus out/zt-events/runs.tsv.
"""
import json, os, re, subprocess

R = 'sankalphs/lci-difftest'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out', 'zt-events')
MARK = re.compile(r'DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
EVJ = re.compile(r'EVENTJSON::(.*)$')


def gh(*a):
    return subprocess.run(['gh'] + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace').stdout


def main():
    os.makedirs(OUT, exist_ok=True)
    runs = json.loads(gh('run', 'list', '-R', R, '--limit', '200', '--json',
                         'databaseId,event,workflowName,headBranch,headSha,conclusion,status,displayTitle,url'))
    runs = [r for r in runs if r['workflowName'] in ('zt-events', 'zt-pr')]
    rows = []
    for r in sorted(runs, key=lambda r: r['databaseId']):
        rid = r['databaseId']
        if r['status'] != 'completed':
            print('not completed:', rid, r['event'], r['status'])
            continue
        log = gh('run', 'view', str(rid), '-R', R, '--log')
        marks, ev = {}, None
        for line in log.splitlines():
            m = MARK.search(line)
            if m and 'echo' not in line:
                marks[m.group(1)] = m.group(2).rstrip()
            m = EVJ.search(line)
            if m and 'jq' not in line:
                try:
                    ev = json.loads(m.group(1))
                except Exception:
                    pass
        try:
            jobs = json.loads(gh('run', 'view', str(rid), '-R', R, '--json', 'jobs'))['jobs']
        except ValueError:
            jobs = []
        doc = {'run': r, 'jobs': [{'name': j['name'], 'conclusion': j['conclusion']} for j in jobs], 'markers': marks}
        json.dump(doc, open(os.path.join(OUT, f'{rid}.json'), 'w', encoding='utf-8'), indent=1)
        if ev is not None:
            json.dump(ev, open(os.path.join(OUT, f'{rid}.event.json'), 'w', encoding='utf-8'), indent=1)
        rows.append('\t'.join(str(x) for x in [rid, r['event'], marks.get('action', ''), r['headBranch'], r['headSha'][:7],
                                               ','.join(j['conclusion'] for j in doc['jobs']), marks.get('ref', ''),
                                               marks.get('ref_name', ''), marks.get('ref_type', ''), marks.get('sha', '')[:7],
                                               marks.get('head_ref', ''), marks.get('base_ref', ''), marks.get('event_ref', '')]))
    hdr = 'run\tevent\taction\theadBranch\theadSha\tjobs\tref\tref_name\tref_type\tsha\thead_ref\tbase_ref\tevent.ref'
    open(os.path.join(OUT, 'runs.tsv'), 'w', encoding='utf-8').write(hdr + '\n' + '\n'.join(rows) + '\n')
    print(hdr)
    print('\n'.join(rows))


if __name__ == '__main__':
    main()
