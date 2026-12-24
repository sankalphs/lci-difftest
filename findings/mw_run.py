#!/usr/bin/env python3
"""mw_run.py <fixture> [mode] [lci args...]   mode: default | isolate | hosted
One single-branch clone, one `lci run --json`; saves the answer, the whole result.json, all step logs and the
text output of `lci run` (TEXT=1) below $MW/res/<fixture>-<mode>/. Env: MW (work folder), LCI (binary), KEEP=1."""
import fcntl, json, os, shutil, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MW = os.environ['MW']
sys.path.insert(0, ROOT + '/harness')
os.environ['DT_HOME'] = MW + '/home'; os.environ['DIFFTEST_WORK'] = MW + '/work'; os.environ['TMPDIR'] = MW + '/t'
import linux_host as L
URL = 'https://github.com/sankalphs/lci-difftest.git'


def env():
    e = L.clean_env()
    for k in ('TMP', 'TEMP', 'GIT_CONFIG_COUNT', 'GIT_EDITOR', 'NODE_PATH', 'NODE_OPTIONS'):
        e.pop(k, None)
    e['JAVA_TOOL_OPTIONS'] = e.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + e['HOME']
    e['GRADLE_USER_HOME'] = e['HOME'] + '/.gradle'
    return e


def clone(fx, e, name='lci-difftest'):
    par = tempfile.mkdtemp(prefix='w', dir=MW + '/work'); w = par + '/' + name; br = 'fx/' + fx
    subprocess.run(['git', 'clone', '-q', '--single-branch', '-b', br, URL, w], check=True, env=e)
    subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], env=e, capture_output=True)
    subprocess.run(['git', '-C', w, 'update-ref', '-d', 'refs/remotes/origin/' + br], check=True, env=e)
    return w


def run(w, e, args, limit='540'):
    lock = open(MW + '/lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX)  # one lci at a time
    try: return _run(w, e, args, limit)
    finally: lock.close()


def _run(w, e, args, limit):
    return subprocess.run(['timeout', '-k', '10', limit, os.environ.get('LCI', 'lci')] + args, cwd=w, env=e,
                          capture_output=True, text=True, errors='replace', stdin=subprocess.DEVNULL)


def main(fx, mode='default', *extra):
    e = env(); w = clone(fx, e); t0 = time.time()
    m = {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}[mode]
    out = f'{MW}/res/{fx}-{mode}' + os.environ.get('TAG', '')
    if os.path.isdir(out): shutil.rmtree(out)
    os.makedirs(out)
    text = os.environ.get('TEXT') == '1'
    p = run(w, e, ['run', '--no-cache'] + ([] if text else ['--json']) + m + list(extra))
    open(out + '/stdout', 'w').write(p.stdout); open(out + '/stderr', 'w').write(p.stderr)
    ld = ''
    if not text:
        try: ld = (json.loads(p.stdout).get('result') or {}).get('log_dir') or ''
        except ValueError: print('BAD JSON', p.stdout[-500:], p.stderr[-500:])
    else:
        rd = w + '/.git/lci/runs'
        if os.path.isdir(rd): ld = rd + '/' + sorted(x for x in os.listdir(rd) if os.path.isdir(rd + '/' + x))[-1]
    if ld and os.path.isdir(ld): shutil.copytree(ld, out + '/run', symlinks=True)
    json.dump({'work': w, 'exit': p.returncode, 'sec': round(time.time() - t0, 1), 'log_dir': ld}, open(out + '/meta.json', 'w'))
    print(fx, mode, 'exit', p.returncode, round(time.time() - t0, 1), 's', w)


if __name__ == '__main__':
    main(*sys.argv[1:])
