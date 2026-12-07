"""Build issues-yx.json from findings/yx.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yx.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())

V = ('\n\nFound by differential testing (lci on Windows 11 against GitHub-hosted runners; the WSL legs could not run '
     'because WSL did not start on the low-memory host, but the code path does not depend on the OS). '
     'lci version: 5b2d0a9. Runner for one file: `python findings/yx_tool.py win <fixture>` in sankalphs/lci-difftest.\n')
extra = {
    1: '\n\nRelated: #84. Commit 57239745 made a null or empty `continue-on-error` false on purpose; that is right for '
       'steps (the step case matches GitHub) but not for the job-level key.',
    2: '\n\nRelated: #298 (the same rule at plan time).',
    3: '\n\nADR 0026 does not list `success()` as a deferred function.',
}
fx = {1: 'yx-min-coenull', 2: 'yx-min-iferrrt', 3: 'yx-min-notsuccess'}
issues = [{'key': f'yx{i}', 'fx': fx[i], 'repro': V, 'title': title[i], 'body': sec[i] + extra[i]} for i in (1, 2, 3)]
json.dump(issues, open('issues-yx.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
