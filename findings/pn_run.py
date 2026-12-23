"""harness/linux_host.py all with parallel log downloads (many small runs per fixture).   python3 findings/pn_run.py <fixture>..."""
import concurrent.futures as cf, json, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import linux_host as L
D = L.D


def one(name, wf, j):
    log = ''
    if j.get('conclusion') not in ('skipped', None):
        for _ in range(3):
            try:
                log = D.sh(['gh', 'api', f'repos/{D.REPO}/actions/jobs/{j["id"]}/logs'])
                break
            except subprocess.CalledProcessError:
                time.sleep(2)
    marks, codes = {}, []
    for line in log.splitlines():
        line = D.TS.sub('', line.rstrip('\r'))
        mm, ee = D.MARK.match(line), D.EXIT.search(line)
        if mm:
            marks[mm.group(1)] = mm.group(2)
        if ee:
            codes.append(int(ee.group(1)))
    open(os.path.join(D.out_dir(name), f'gh-{j["id"]}.log'), 'w', encoding='utf-8').write(log)
    return wf + '/' + j['name'], {'conclusion': j['conclusion'], 'os': D.job_os(j.get('labels') or []), 'labels': j.get('labels'), 'markers': marks,
                                  'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []], 'exit_codes': codes, 'url': j['html_url']}


def gh(name, timeout=3600):
    m, t0 = D.meta(name), time.time()
    while time.time() - t0 < timeout:
        runs = D.api(f'repos/{D.REPO}/actions/runs?head_sha={m["sha"]}&per_page=100')['workflow_runs']
        if runs and time.time() - m['pushed'] > 45 and all(r['status'] == 'completed' for r in runs):
            break
        time.sleep(15)
    res = {'runs': [], 'jobs': {}}
    with cf.ThreadPoolExecutor(12) as ex:
        def lst(r):
            return r, D.api(f'repos/{D.REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest')['jobs']
        fs = []
        for r, jobs in ex.map(lst, runs):
            res['runs'].append({'id': r['id'], 'path': r['path'], 'conclusion': r['conclusion'], 'url': r['html_url']})
            fs += [ex.submit(one, name, os.path.basename(r['path']), j) for j in jobs]
        for f in fs:
            k, v = f.result()
            while k in res['jobs']:
                k += ' (dup)'
            res['jobs'][k] = v
    json.dump(res, open(os.path.join(D.out_dir(name), 'gh.json'), 'w', encoding='utf-8'), indent=1)
    c = os.path.join(D.out_dir(name), 'counts.json')
    if os.path.exists(c):
        os.remove(c)
    print('gh', name, len(res['jobs']), 'jobs', flush=True)


D.gh = gh
if sys.argv[1] == 'gh':
    for n in sys.argv[2:]:
        gh(n)
else:
    L.run_all(sys.argv[1:])
