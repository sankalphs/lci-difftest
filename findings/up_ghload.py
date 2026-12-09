#!/usr/bin/env python3
"""UP: scrape GitHub's 'Invalid workflow file' errors of each run of a branch.

python findings/up_ghload.py <fixture>   -> out/<fixture>/up-gh-errors.json {file: [errors]}
"""
import html, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def main(fx):
    runs = json.loads(subprocess.run(
        ['gh', 'run', 'list', '-R', 'sankalphs/lci-difftest', '--branch', 'fx/' + fx, '--limit', '200',
         '--json', 'databaseId,conclusion,name,headSha'], capture_output=True, text=True, check=True).stdout)
    res = {}
    for r in runs:
        f = os.path.basename(r['name']) if r['name'].startswith('.github/') else r['name']
        if r['conclusion'] == 'success' or not r['name'].startswith('.github/'):
            res[f] = {'run': r['databaseId'], 'conclusion': r['conclusion'], 'errors': []}
            continue
        t = html.unescape(urllib.request.urlopen(
            f'https://github.com/sankalphs/lci-difftest/actions/runs/{r["databaseId"]}').read().decode('utf-8', 'replace'))
        errs = sorted(set(m.strip() for m in re.findall(r'(\(Line: \d+, Col: \d+\): [^\n<]*?)(?=, \(Line:|</|\n|$)', t)))
        res[f] = {'run': r['databaseId'], 'conclusion': r['conclusion'], 'errors': errs[:6]}
    p = os.path.join(ROOT, 'out', fx, 'up-gh-errors.json')
    json.dump(res, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    for f in sorted(res):
        print(f, res[f]['conclusion'], (res[f]['errors'] or [''])[0][:160])


if __name__ == '__main__':
    main(sys.argv[1])
