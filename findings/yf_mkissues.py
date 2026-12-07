"""Build issues-yf.json and comment files from findings/yf.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yf.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, head, com = {}, {}, ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    if n:
        k = int(n.group(1))
        sec[k] = body
        head[k] = h[len(n.group(0)):].strip()
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
fx = {1: 'yf-min-symdotdot', 2: 'yf-min-relpath', 3: 'yf-min-relshell', 4: 'yf-min-wdspace'}
titles = {
    1: 'Linux: a working-directory with .. after a symlinked directory is cleaned as text (lnk/.. = workspace); GitHub resolves the link first (lnk/.. = parent of the link target)',
    2: "A relative GITHUB_PATH entry (fk, node_modules/.bin) is used to find the step's shell (bash, python); GitHub ignores it for the shell lookup (with a working-directory the lci step fails to start)",
    3: 'A custom shell given as a relative path (shell: ./tools/myshell {0}) runs in lci; GitHub fails the step (false green)',
    4: "(low) Spaces and tabs around a literal working-directory (step or defaults.run) are kept in lci; GitHub trims them",
}
issues = [{'key': f'yf{k}', 'fx': fx[k], 'repro': V, 'title': titles[k], 'body': sec[k]} for k in sorted(sec)]
json.dump(issues, open('issues-yf.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

for blk in re.split(r'^- \*\*#', com, flags=re.M)[1:]:
    num = re.match(r'(\d+)\*\*', blk).group(1)
    txt = re.sub(r'\s*\n\s+', ' ', blk.split('**', 1)[1]).strip()
    open(f'yf_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YF, lci 5b2d0a9, Windows and WSL):\n\n' + txt + '\n')
    print('comment', num)
print(len(issues), sorted(sec), [head[k][:60] for k in sorted(head)])
