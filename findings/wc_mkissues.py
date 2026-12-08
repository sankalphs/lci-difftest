"""Build issues-wc.json and the #45 comment from findings/wc.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
text = open('wc.md', encoding='utf-8').read()
sec, title, com = {}, {}, ''
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    if n:
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9. Cross-run Linux checks: `findings/wc_linux2.sh`, `findings/wc_ro4.sh` in '
     '[sankalphs/lci-difftest](https://github.com/sankalphs/lci-difftest) (one WSL session; /tmp is a tmpfs).\n')
short = {1: 'runner.workspace ($GITHUB_WORKSPACE/..) is never emptied: files stay for the next --isolate/--hosted run, or land in the OS temp dir for a fresh isolated leg',
         3: '(low, design question) The OS temp dir is shared by all jobs, parallel legs and runs; lci sets no per-leg TMPDIR/TEMP/TMP'}
fx = {1: 'wc-min-rw', 2: 'wc-ro', 3: 'wc-legs'}
issues = []
for i in (1, 2, 3):
    t = title[i] if len(title[i]) <= 200 else short[i]
    issues.append({'key': f'wc{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-wc.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for b in re.split(r'^- \*\*', com, flags=re.M)[1:]:
    m = re.match(r'#(\d+)', b)
    if not m:
        continue
    rest = re.sub(r'^[\s*]*(\([^)]*\))?[\s:]*', '', b.split('**', 1)[1])
    open(f'wc_c{m.group(1)}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (WC, lci 5b2d0a9, Windows and WSL): ' + link(fix(rest)) + '\n')
    print('comment', m.group(1))
for it in issues:
    print(it['key'], len(it['title']), it['fx'], re.findall(r'(?<![\w/])#\d+', it['body']))
