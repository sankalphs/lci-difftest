"""Write the YT comment files (no new issues) from findings/yt.md."""
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yt.md', encoding='utf-8').read()
com = re.split(r'^## Comment candidates\s*$', text, flags=re.M)[1]
com = re.split(r'^## ', com, flags=re.M)[0]
link = lambda s: re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
for b in re.split(r'^- \*\*', com, flags=re.M)[1:]:
    m = re.match(r'#(\d+)', b)
    if not m:
        print('skip', b[:60])
        continue
    rest = re.sub(r'^[\s*]*(\([^)]*\))?[\s:]*', '', b.split('**', 1)[1])
    open(f'yt_c{m.group(1)}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YT, lci 5b2d0a9, WSL Ubuntu 26.04): ' + link(fix(rest)) + '\n')
    print('comment', m.group(1))
