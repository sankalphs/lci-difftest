"""Fetch the GitHub job logs of a run to files, keep only DIFF:: lines and step results.
Usage: python findings/yu_ghlogs.py <run_id> <outfile>. Big logs are deleted after the scan."""
import json, os, re, subprocess, sys, tempfile

REPO = 'sankalphs/lci-difftest'
run, outfile = sys.argv[1], sys.argv[2]
jobs = json.loads(subprocess.run(['gh', 'run', 'view', run, '-R', REPO, '--json', 'jobs'],
                                 capture_output=True, check=True).stdout)['jobs']
mark = re.compile(rb'DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
res = []
for j in jobs:
    tmp = os.path.join(tempfile.gettempdir(), f'yu-gh-{j["databaseId"]}.log')
    with open(tmp, 'wb') as f:
        p = subprocess.run(['gh', 'api', '--allow-escape-sequences',
                            f'repos/{REPO}/actions/jobs/{j["databaseId"]}/logs'], stdout=f, stderr=subprocess.PIPE)
    markers, ann = {}, []
    with open(tmp, 'rb') as f:
        for line in f:
            line = line.rstrip(b'\r\n')
            body = line.split(b' ', 1)[1] if line[:2] == b'20' and b' ' in line else line
            m = mark.match(body)
            if m:
                markers[m.group(1).decode()] = m.group(2).decode('utf-8', 'backslashreplace')[:300]
            elif body.startswith(b'##[error]') or body.startswith(b'##[warning]'):
                ann.append(body[:200].decode('utf-8', 'backslashreplace'))
    size = os.path.getsize(tmp)
    os.remove(tmp)
    res.append({'name': j['name'], 'conclusion': j['conclusion'], 'size': size, 'err': p.stderr.decode()[:200],
                'steps': [[s['name'][:60], s['conclusion']] for s in j['steps']], 'markers': markers,
                'annotations': ann[:20]})
json.dump(res, open(outfile, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for r in res:
    print(r['name'], r['conclusion'], r['size'], r['err'][:80])
    for k, v in sorted(r['markers'].items()):
        print('   ', k, '=', v[:150])
