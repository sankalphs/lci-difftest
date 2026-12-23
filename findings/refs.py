"""Print each #N in issue bodies with the title of that issue in sankalphs/lci. Usage: refs.py <issues.json|comment.md>..."""
import glob, json, re, subprocess, sys
S = {}
def title(n):
    if n not in S:
        r = subprocess.run(['gh', 'api', f'repos/sankalphs/lci/issues/{n}', '--jq', '.title'], capture_output=True, text=True)
        S[n] = r.stdout.strip() if r.returncode == 0 else 'NOT FOUND'
    return S[n]
for f in sys.argv[1:]:
    for x in (json.load(open(f)) if f.endswith('.json') else [{'key': f, 'title': '', 'body': open(f).read()}]):
        t = x['title'] + '\n' + x['body']
        for m in sorted({int(m[1]): m for m in re.finditer(r'(?<![\w/&])#(\d{1,4})\b', t)}.items()):
            n, k = m
            print(f"{x['key']} #{n} [{t[max(0, k.start()-60):k.end()+30]!r}] => {title(n)[:110]}")
