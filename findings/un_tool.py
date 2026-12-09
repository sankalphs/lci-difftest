#!/usr/bin/env python3
"""UN driver: rerun the lci legs of a published fixture with an odd temp dir name.

  python findings/un_tool.py win|linux <fixture> <tag> <name-file> [work]

<name-file> holds the dir name (UTF-8, one line, no newline kept). The lci leg runs with
TMP/TEMP (Windows) or TMPDIR (WSL) set to <base>/<name>, so RUNNER_TEMP is inside it.
With 'work' the clone dir (DIFFTEST_WORK) is inside it too. The result goes to
out/<fixture>/<side>_<tag>.json and is compared with gh.json (conclusion, markers).
"""
import json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://github.com/sankalphs/lci-difftest.git'
SCRATCH = os.environ.get('UN_SCRATCH') or os.path.join(os.environ['LOCALAPPDATA'], 'Temp', 'un-scratch')
LINUX_PATH = '$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'


def wsl_path(p):
    p = os.path.abspath(p).replace('\\', '/')
    return '/mnt/' + p[0].lower() + p[2:]


def main():
    side, fx, tag, name_file = sys.argv[1:5]
    work_odd = len(sys.argv) > 5 and sys.argv[5] == 'work'
    name = open(name_file, encoding='utf-8').read().rstrip('\n')
    meta = json.load(open(os.path.join(ROOT, 'out', fx, 'meta.json')))
    cfgp = os.path.join(ROOT, 'fixtures', fx, 'difftest.json')
    extra = json.load(open(cfgp)).get('lci_args', []) if os.path.exists(cfgp) else []
    out = os.path.join(ROOT, 'out', fx, f'{side}_{tag}.json')
    if side == 'win':
        tmp = os.path.join(SCRATCH, name)
        os.makedirs(tmp, exist_ok=True)
        env = dict(os.environ, TMP=tmp, TEMP=tmp,
                   DIFFTEST_WORK=os.path.join(tmp if work_odd else SCRATCH, 'work'),
                   PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
        subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'local.py'), URL, meta['branch'], meta['sha'], out]
                       + extra, check=True, env=env)
    else:
        sh = os.path.join(SCRATCH, f'un_linux_{tag}.sh')
        os.makedirs(SCRATCH, exist_ok=True)
        args = ' '.join("'" + a + "'" for a in extra)
        work = '"$T/work"' if work_odd else '"$HOME/difftest-work-un"'
        open(sh, 'w', encoding='utf-8', newline='\n').write(
            f'export PATH={LINUX_PATH}\n'
            f'name=$(cat \'{wsl_path(name_file)}\')\n'
            'T="/tmp/un-odd/$name"\nmkdir -p "$T"\n'
            f'export TMPDIR="$T" DIFFTEST_WORK={work}\ncd ~\n'
            f"python3 '{wsl_path(os.path.join(ROOT, 'harness', 'local.py'))}' '{URL}' '{meta['branch']}' "
            f"'{meta['sha']}' '{wsl_path(out)}' {args}\n")
        subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'bash', wsl_path(sh)], check=True,
                       env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    osname = 'windows' if side == 'win' else 'linux'
    gh = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json'), encoding='utf-8'))
    loc = json.load(open(out, encoding='utf-8'))
    print('lci exit', loc['exit'], 'error', json.dumps(loc.get('error'))[:300])
    nd = 0
    for k, g in sorted(gh['jobs'].items()):
        if g['os'] != osname:
            continue
        l = loc['jobs'].get(k)
        if l is None:
            print('MISSING job', k)
            nd += 1
            continue
        if g['conclusion'] != l['conclusion']:
            print(f'{k}: conclusion gh={g["conclusion"]} lci={l["conclusion"]}')
            nd += 1
        for m in sorted(set(g['markers']) | set(l['markers'])):
            a, b = g['markers'].get(m), l['markers'].get(m)
            if a != b:
                print(f'{k}: {m}: gh={a!r} lci={b!r}')
                nd += 1
    print('diffs', nd)


if __name__ == '__main__':
    main()
