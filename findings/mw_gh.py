#!/usr/bin/env python3
"""mw_gh.py <fixture>...  GitHub side of a fixture (runs of the sha in out/<fixture>/meta.json): jobs, steps, logs, annotations -> $MW/gh/<fixture>.json"""
import concurrent.futures as cf, json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MW = os.environ['MW']
R = 'repos/sankalphs/lci-difftest'


def api(p, raw=False):
    for i in range(4):
        r = subprocess.run(['gh', 'api', p], capture_output=True)
        if r.returncode == 0: return r.stdout.decode('utf-8', 'replace') if raw else json.loads(r.stdout)
        if b'404' in r.stderr or b'410' in r.stderr: break
        time.sleep(3)
    return '' if raw else None


def job(j, wf):
    log = '' if j['conclusion'] in ('skipped', None) else api(f"{R}/actions/jobs/{j['id']}/logs", True)
    ann = api(f"{R}/check-runs/{j['id']}/annotations?per_page=100") or []
    return wf + '/' + j['name'], {'id': j['id'], 'c': j['conclusion'], 'url': j['html_url'], 'steps': [[s['number'], s['name'], s['conclusion']] for s in j.get('steps') or []],
                                  'log': log, 'ann': [{k: a.get(k) for k in ('path', 'start_line', 'end_line', 'start_column', 'annotation_level', 'title', 'message')} for a in ann]}


def main(fx):
    sha = json.load(open(f'{ROOT}/out/{fx}/meta.json'))['sha']
    runs = api(f'{R}/actions/runs?head_sha={sha}&per_page=100')['workflow_runs']
    if any(r['status'] != 'completed' for r in runs): print('NOT DONE', fx)
    out = {'sha': sha, 'runs': [{'id': r['id'], 'path': r['path'], 'name': r['name'], 'c': r['conclusion'], 'url': r['html_url']} for r in runs], 'jobs': {}}
    todo = []
    for r in runs:
        pg = 1
        while True:
            js = api(f"{R}/actions/runs/{r['id']}/jobs?per_page=100&page={pg}")['jobs']
            todo += [(j, os.path.basename(r['path'])) for j in js]
            if len(js) < 100: break
            pg += 1
    with cf.ThreadPoolExecutor(6) as ex:
        for k, v in ex.map(lambda a: job(*a), todo):
            while k in out['jobs']: k += '#'
            out['jobs'][k] = v
    json.dump(out, open(f'{MW}/gh/{fx}.json', 'w'), indent=1); print(fx, len(out['jobs']), 'jobs', sum(1 for v in out['jobs'].values() if v['c'] == 'failure'), 'red')


if __name__ == '__main__':
    for f in sys.argv[1:]: main(f)
