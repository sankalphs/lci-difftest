"""Duplicate search with retries: python findings/xz_search.py "<words>" ["<words>" ...]"""
import json, subprocess, sys

for q in sys.argv[1:]:
    for repo in ('sankalphs/lci', 'Sathvikar01/lci'):
        for _ in range(4):
            p = subprocess.run(['gh', 'issue', 'list', '-R', repo, '--state', 'all', '--search', q, '--limit', '8',
                                '--json', 'number,title'], capture_output=True, text=True, encoding='utf-8')
            if p.returncode == 0:
                break
        try:
            res = json.loads(p.stdout)
        except Exception:
            res = [{'number': '?', 'title': 'ERROR ' + p.stderr[:100]}]
        print(f'== {repo}: {q}')
        for r in res:
            print(f"  {r['number']} {r['title'][:150]}")
