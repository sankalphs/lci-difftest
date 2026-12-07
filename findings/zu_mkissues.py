"""Build issues-zu.json from findings/zu.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zu.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nlci version: 5b2d0a9 (Windows and WSL). The harness runs lci once with `--no-cache`, so it cannot show this; '
     'use `findings/zu_cache.py` in sankalphs/lci-difftest (runs lci several times in throwaway clones).\n')

issues = [
    {'key': 'zu2-cache-push-range', 'fx': 'zu-cache',
     'title': 'Leg cache key lacks the push range: a cached pass is reused after origin/<branch> moves or is deleted (event before/created/forced/commits change), false green',
     'body': sec[2] + V},
    {'key': 'zu1-cache-tojson-github', 'fx': 'zu-cache',
     'title': 'Leg cache: toJSON(github) is not seen as a read of github.run_attempt (or run_number/run_id); --rerun reuses the cached pass, false green',
     'body': sec[1] + V},
]
json.dump(issues, open('issues-zu.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
