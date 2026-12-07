"""XA: compare job names and step names (incl. Pre/Post) GitHub vs lci, without the harness dict collapse.

Usage: python findings/xa_cmp.py <fixture>...  (from D:\\Coding\\lci-difftest, after `all`)
Writes out/<fixture>/names.md and prints it.
"""
import glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sankalphs/lci-difftest'


def api(path):
    out = subprocess.run(['gh', 'api', path], capture_output=True, text=True, encoding='utf-8').stdout
    return json.loads(out or '{}')


def lci_result(side, work):
    if side == 'windows':
        fs = glob.glob(os.path.join(work, '.git', 'lci', 'runs', '*', 'result.json'))
        return json.load(open(fs[0], encoding='utf-8')) if fs else {}
    out = subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'bash', '-c',
                          f"cat {work}/.git/lci/runs/*/result.json"], capture_output=True, text=True,
                         encoding='utf-8', env=dict(os.environ, MSYS_NO_PATHCONV='1')).stdout
    return json.loads(out) if out.strip() else {}


def gh_rows(ghr, osname):
    rows = []
    for r in ghr['runs']:
        run = api(f'repos/{REPO}/actions/runs/{r["id"]}')
        wf = os.path.basename(r['path'])
        rows.append(f'RUN {wf}: name={run.get("name")!r} title={run.get("display_title")!r} concl={run.get("conclusion")}')
        jobs = api(f'repos/{REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest').get('jobs', [])
        for j in sorted(jobs, key=lambda j: j['name']):
            labels = ' '.join(j.get('labels') or [])
            if osname not in labels and not (osname == 'linux' and 'ubuntu' in labels):
                if labels:
                    continue
            rows.append(f'JOB {wf}/{j["name"]!r} {j["conclusion"]}')
            for s in j.get('steps') or []:
                rows.append(f'   {s["number"]:>2} {s["name"]!r} {s["conclusion"]}')
    return rows


def lci_rows(res):
    rows = []
    for w in res.get('workflow_runs', []) or []:
        rows.append('WF ' + json.dumps(w))
    for job in sorted(res.get('jobs', []), key=lambda j: j['key']):
        legs = job.get('legs') or []
        if not legs:
            rows.append(f'JOB {job["key"]} name={job.get("name")!r} {job.get("status")} {job.get("reason", "")}')
        for leg in legs:
            rows.append(f'JOB {job["key"]}#{leg.get("index")} {leg.get("name")!r} {leg.get("status")} {leg.get("reason", "")}')
            for s in leg.get('steps') or []:
                rows.append(f'   {s.get("number"):>2} {s.get("name")!r} {s.get("conclusion") or s.get("status")}')
    for f in res.get('failures', []) or []:
        rows.append('FAIL ' + json.dumps({k: f.get(k) for k in ('job', 'leg', 'leg_name', 'step', 'step_name', 'exit_code', 'hint') if k in f}))
    return rows


def main(names):
    for name in names:
        d = os.path.join(ROOT, 'out', name)
        ghr = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
        lines = [f'# names {name}', '']
        for side in ('windows', 'linux'):
            p = os.path.join(d, side + '.json')
            if not os.path.exists(p):
                continue
            loc = json.load(open(p, encoding='utf-8'))
            res = lci_result(side, loc['work'])
            lines += [f'## {side} GitHub', ''] + gh_rows(ghr, side) + ['', f'## {side} lci ({loc["work"]})', '']
            lines += lci_rows(res) + ['']
        open(os.path.join(d, 'names.md'), 'w', encoding='utf-8').write('\n'.join(lines))
        print('\n'.join(lines))


if __name__ == '__main__':
    main(sys.argv[1:])
