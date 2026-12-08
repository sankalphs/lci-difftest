"""Build issues-wg.json from findings/wg.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('wg.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
short = {
    1: '(low) actions/cache: a runner.temp path line is cleaned (./, //, x/../x, \\) before it becomes the cache version; lci restores where GitHub misses (false green)',
    3: '(low) Windows: a version file given as a rooted path without a drive (/sub/go.mod, \\sub\\go.mod) is read from the workspace; GitHub reads the drive root and fails',
    5: '(low) setup-node node-version-file is read as a plain path; setup-node always joins it to GITHUB_WORKSPACE (absolute fails on GitHub, /x on Linux is <workspace>/x)',
    6: '(low) Windows: lci run from a cwd with a lower-case drive letter gives GITHUB_WORKSPACE / github.workspace / RUNNER_WORKSPACE a lower-case drive; GitHub is upper case',
}
fx = {1: 'wg-min-tempform', 2: 'wg-min-isocache', 3: 'wg-min-rootedver', 4: 'wg-min-copathcase', 5: 'wg-min-nodeverfile', 6: 'wg-min-lcdrive'}
issues = []
for i in range(1, 7):
    t = short.get(i, title[i])
    issues.append({'key': f'wg{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-wg.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
