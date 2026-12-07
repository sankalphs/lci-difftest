"""Build issues-zw.json and the #187 comment from findings/zw.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zw.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nlci version: 5b2d0a9 (Windows and WSL). The harness runs lci once with `--no-cache`; the cache cases use '
     '`findings/zw_cache.py` in sankalphs/lci-difftest (several lci runs in throwaway clones).\n')

issues = [
    {'key': 'zw12-task-cache-commit', 'fx': 'zw-min-taskwip',
     'title': 'task_cache: a job that reads the commit through toJSON(github) or the checkout commit output reuses the pass (and outputs) of another commit, false green',
     'body': '## toJSON(github)\n\n' + sec[1] + '\n\n## checkout `commit` output\n\n' + sec[2]
     + '\n\nRelated: #188 (leg cache: toJSON(github) and run_attempt).' + V},
    {'key': 'zw5-action-dir-mutation', 'fx': 'zw-astate',
     'title': 'Remote action cache: files an action changes in its own directory stay for later jobs and later runs, also with --no-cache (GitHub gives each job a fresh copy)',
     'body': sec[5] + '\n\nRelated: #44 (broken cache entries).' + V},
    {'key': 'zw3-cache-line-endings', 'fx': 'zw-cache',
     'title': '(low) Leg cache: a line-ending change (core.autocrlf, .git/info/attributes) changes the checked-out files but not the key, stale green',
     'body': sec[3] + '\n\nNot a GitHub difference: a cache hit gives a different result from a fresh lci run. '
     'Do not run `fixtures/zw-cache` through the harness (it holds `toJSON(secrets)`, so the GitHub run is `action_required`).' + V},
]
json.dump(issues, open('issues-zw.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('zw_c187.md', 'w', encoding='utf-8').write(
    'Another ref input that is not in the key (low; not a GitHub difference, local stale green):\n\n' + sec[4] + V)
print(len(issues), sorted(sec))
