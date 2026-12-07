"""Build issues-xo.json from findings/xo.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xo.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, ttl = {}, {}
for p in parts[1:]:
    n = re.match(r'F(\d+)\. (.*)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body
        ttl[int(n.group(1))] = n.group(2).replace('`', '').strip()

V = '\n\nlci version: 5b2d0a9 (Windows and WSL unless the title names one OS).\n'
I = lambda k, fx, n, low=False, extra='': {
    'key': k, 'fx': fx, 'title': ('(low) ' if low else '') + ttl[n], 'body': sec[n] + extra + V}

issues = [
    I('xo4-empty-input', 'xo-min-emptyin', 4),
    I('xo1-trailing-slash', 'xo-min-trailsep', 1, extra='\n\nThe same applies to actions/cache paths (filed separately).'),
    I('xo2-bracket', 'xo-min-bracket', 2, extra='\n\nThe same applies to actions/cache paths (filed separately).'),
    I('xo3-backslash', 'xo-min-bsesc', 3, extra='\n\nThe same applies to actions/cache paths (filed separately).'),
    I('xo11-cache-paths', 'xo-cachepath', 11),
    {'key': 'xo5-6-9-names-win', 'fx': 'xo-min-namewin',
     'title': '(low) Artifact names: Windows fails names with control characters and makes case-only different names collide; lci refuses the name "." (GitHub accepts all three)',
     'body': '### ' + ttl[5] + '\n\n' + sec[5] + '\n\n### ' + ttl[6] + '\n\n' + sec[6] + '\n\n### ' + ttl[9] + '\n\n' + sec[9] + V},
    I('xo7-ntfs-char', 'xo-min-bracket', 7, low=True),
    I('xo10-dl-posix', 'xo-min-dlposix', 10, low=True),
    I('xo12-dl-extglob', 'xo-min-dlposix', 12, low=True),
]
json.dump(issues, open('issues-xo.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for i in issues:
    print(len(i['title']), i['title'][:110])
