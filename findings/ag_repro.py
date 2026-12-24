"""Run the repro block of each entry of issues-ag.json and of each ag_c*.md exactly as written, each in a new empty folder.
usage: AG_WORK=<own folder> AG_LCI=<binary> ag_repro.py <label> [key...]   key: ag1, c1079, ...; the other private folders come from the caller"""
import glob, json, os, re, shutil, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.realpath(os.environ['AG_WORK']); label, want = sys.argv[1], sys.argv[2:]
assert os.path.isdir(W) and W.count('/') > 3
T = {x['key']: x['body'] for x in json.load(open(H + '/issues-ag.json'))}
T.update({os.path.basename(p)[3:-3]: open(p).read() for p in glob.glob(H + '/ag_c*.md')})
b = f'{W}/bin-{label}'; os.makedirs(b, exist_ok=True)
if not os.path.lexists(b + '/lci'): os.symlink(os.path.realpath(os.environ['AG_LCI']), b + '/lci')
for k in want or sorted(T):
    s = re.search(r'\*\*Repro\*\*.*?```sh\n(.*?)```', T[k], re.S)[1]
    w = tempfile.mkdtemp(prefix='', dir=W); os.mkdir(w + '/t')   # short: a socket path has at most 107 bytes
    e = dict(os.environ, PATH=b + ':' + os.environ['PATH'], TMPDIR=w + '/t'); os.mkdir(w + '/w')
    if e.get('JAVA_TOOL_OPTIONS'): e['JAVA_TOOL_OPTIONS'] += f' -Duser.home={w}/w/home'
    try:
        r = subprocess.run(['bash', '-c', s], cwd=w + '/w', env=e, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=280); out = r.stdout
    except subprocess.TimeoutExpired as x: out = f'TIMEOUT {x.stdout}'
    print(f'### {label} {k}\n' + '\n'.join(l[:400] for l in out.splitlines() if 'Picked up' not in l), flush=True)
    if os.path.realpath(w).startswith(W + '/'):
        subprocess.run(['chmod', '-R', 'u+w', w]); shutil.rmtree(w)
