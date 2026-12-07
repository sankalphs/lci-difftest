"""Build issues-yc.json from findings/yc.md (YC stopped at the rate limit after its report was complete)."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yc.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, head = {}, {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
        k = int(n.group(1))
        sec[k] = body
        head[k] = re.sub(r'`', '', h[len(n.group(0)):]).strip()

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result unless the text says otherwise).\n')
fx = {1: 'yc-min-oldref', 2: 'yc-min-post-coe', 3: 'yc-min-post-path', 4: 'yc-min-save-empty', 5: 'yc-min-pathlines',
      6: 'yc-min-dirmode2', 7: 'yc-min-keybytes', 8: 'yc-min-home', 9: 'yc-min-filedir'}
extra = {1: '\n\nRelated: #150 (the same "Set up job" failure for remote actions).',
         3: '\n\nRelated: #299 (the same rule for node action posts).'}
issues = []
for k in sorted(sec):
    t = head[k]
    issues.append({'key': f'yc{k}', 'fx': fx[k], 'repro': V, 'title': t[:250], 'body': sec[k] + extra.get(k, '')})
json.dump(issues, open('issues-yc.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for i in issues:
    print(len(i['title']), i['title'][:100])
