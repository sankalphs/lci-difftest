#!/usr/bin/env python3
"""List published fixtures that are fit for the partial-run comparison of MQ (many jobs, no job that changes the machine)."""
import glob, json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = re.compile(r'sudo|apt|npm |yarn|corepack|pnpm|gem |zef |docker|container:|services:|swapoff|/etc|/usr|/opt|/tmp|pkill|killall|rm -rf|setsid|nohup|curl|wget|http|secrets|windows|macos|pip |setup-|git config --global|\.gitconfig|submodule|lfs|ulimit|kill|\$HOME|~/|RUNNER_TOOL|fallocate|dd if|chown|fork|while (true|:)|/proc|/dev/(shm|sd)|environment:|cron|yes \||sleep \$|date \+|RANDOM|date -u', re.I)
rows = []
for m in sorted(glob.glob(R + '/out/*/meta.json')):
    n = os.path.basename(os.path.dirname(m)); d = R + '/fixtures/' + n; o = R + '/out/' + n
    if n.startswith('mq-') or not os.path.exists(o + '/gh.json') or not os.path.isdir(d + '/.github/workflows'): continue
    t, act = '', ''
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f)
            try: s = open(p, encoding='utf-8', errors='replace').read() if os.path.getsize(p) < 200000 else 'sudo'
            except OSError: s = 'sudo'
            t += s
    if BAD.search(t): continue
    g = json.load(open(o + '/gh.json'))
    if not g['runs'] or not g['jobs']: continue
    sl = sum(float(x) for x in re.findall(r'sleep (\d+(?:\.\d+)?)', t))
    f = [k for k, r in (('matrix', r'matrix:'), ('dyn', r'matrix:.*fromJSON|matrix: \$'), ('call', r'uses: \./\.github/workflows'), ('needs', r'needs:'), ('status', r'(always|failure|cancelled)\(\)'), ('outputs', r'outputs:'), ('artifact', r'-artifact@'), ('cache', r'actions/cache'), ('conc', r'concurrency:'), ('strategy', r'strategy\.job-|max-parallel|fail-fast'), ('coe', 'continue-on-error'), ('ifs', r'\n    if:')) if re.search(r, t)]
    rows.append((len(f), n, len(g['jobs']), len(g['runs']), sl, ','.join(f)))
rows.sort(reverse=True)
for r in rows:
    print(*r)
