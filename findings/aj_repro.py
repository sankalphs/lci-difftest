"""Run the repro block of each entry of issues-aj.json and of each aj_c*.md exactly as written, each in a new empty folder.
usage: AJ_WORK=<own folder with a short path> LCI=<binary> aj_repro.py <label> [key...]   key: aj1, c1097, ...; the other private folders come from the caller"""
import glob, json, os, re, shutil, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.realpath(os.environ['AJ_WORK']); label, want = sys.argv[1], sys.argv[2:]
assert os.path.isdir(W) and W.count('/') >= 2
T = {x['key']: x['body'] for x in json.load(open(H + '/issues-aj.json'))}
T.update({os.path.basename(p)[3:-3]: open(p).read() for p in glob.glob(H + '/aj_c*.md')})
for k in want or sorted(T):
    s = re.search(r'\*\*Repro\*\*.*?```sh\n(.*?)```', T[k], re.S)[1]
    w = tempfile.mkdtemp(prefix='', dir=W); os.mkdir(w + '/t'); os.mkdir(w + '/w')
    e = dict(os.environ, PATH=os.path.dirname(os.environ['LCI']) + ':' + os.environ['PATH'], TMPDIR=w + '/t')
    try:
        r = subprocess.run(['bash', '-c', s], cwd=w + '/w', env=e, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=500); out = r.stdout
    except subprocess.TimeoutExpired as x: out = f'TIMEOUT {x.stdout}'
    print(f'### {label} {k}\n' + '\n'.join(l[:400] for l in out.splitlines() if 'Picked up' not in l), flush=True)
    if os.path.realpath(w).startswith(W + '/'):
        subprocess.run(['chmod', '-R', 'u+w', w]); shutil.rmtree(w, ignore_errors=True)
