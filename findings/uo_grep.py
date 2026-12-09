# UO: newest private-state runs whose result.json names <branch>; grep their step logs. Usage: uo_grep.py <runs_root> <branch> <regex> [n_runs]
import glob, json, os, re, sys
root, br, pat = sys.argv[1:4]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 2
rs = [os.path.dirname(f) for f in glob.glob(root + '/*/result.json') if br in open(f, encoding='utf-8', errors='replace').read()]
rs.sort(key=os.path.getmtime)
for rd in rs[-n:]:
    print('== run', os.path.basename(rd))
    for lf in sorted(glob.glob(rd + '/**/*.log', recursive=True)):
        for line in open(lf, encoding='utf-8', errors='replace'):
            if re.search(pat, line):
                print('  ', os.path.relpath(lf, rd), line.strip()[:220])
