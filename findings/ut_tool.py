#!/usr/bin/env python3
"""UT: reuse layers of lci main vs installed 5b2d0a9, cold -> warm, private lci dirs per build.

Usage (from D:\\Coding\\lci-difftest):
  python findings/ut_tool.py win  <build> <fx>     # build = main | base
  python findings/ut_tool.py linux <build> <fx>    # same in WSL (one script: all runs in one session)
  python findings/ut_tool.py show <fx>             # per run: leg modes, reuse notes, markers vs GitHub
Plan (one clone, fx/<fx>, unpushed branch as vz_tool.local): c1, c1 again, c2, c3, c3 --no-cache.
Writes out/ut/<fx>/<build>-<host>.json. Commits come from out/<fx>/vz-meta.json (vz_tool.py publish).
Windows: binaries %TEMP%/ut-bin/lci.exe (main), ~/AppData/Local/Programs/lci/lci.exe (base);
  dirs %TEMP%/ut-<build>/{state,tools,actions,work}. WSL: /tmp/ut-bin/lci (main), ~/.local/bin/lci (base);
  dirs /var/tmp/ut-<build>/...
"""
import json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vz_tool as vz  # noqa: E402
d = vz.d

TEMP = os.environ.get('TEMP', '/tmp')
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
UT = re.compile(r'^(?:\S+\s+)?UT::([A-Za-z0-9_]+)=(.*)$')
NOTE = re.compile(r'npm ci|snapshot|fast venv|pip template|duplicate|task cache|reuse', re.I)


def out_dir(fx):
    p = os.path.join(d.ROOT, 'out', 'ut', fx)
    os.makedirs(p, exist_ok=True)
    return p


def free_mb():
    if sys.platform != 'win32':
        for line in open('/proc/meminfo'):
            if line.startswith('MemAvailable'):
                return int(line.split()[1]) // 1024
        return 99999
    o = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True).stdout.strip()
    try:
        return int(o)
    except ValueError:
        return 99999


def mem_gate(need=1500):
    t0 = time.time()
    m = free_mb()
    while m < need and time.time() - t0 < 1800:
        print(f'LOWMEM {m} MB, waiting', flush=True)
        time.sleep(30)
        m = free_mb()
    print('free MB', m, flush=True)
    return m


def parse(stdout):
    res = {'legs': {}, 'error': None, 'reused': [], 'summary': {}, 'warnings': []}
    try:
        env = json.loads(stdout)
    except Exception:
        res['error'] = 'bad json: ' + stdout[-800:]
        return res
    if env.get('error'):
        res['error'] = env['error']
    r = env.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['ok'] = env.get('ok')
    res['reused'] = full.get('reused', r.get('reused', [])) or []
    res['summary'] = {k: v for k, v in (full.get('summary') or r.get('summary') or {}).items()
                      if 'step' in k or 'leg' in k}
    res['warnings'] = [str(w)[:400] for w in (full.get('warnings') or r.get('warnings') or [])]
    for job in full.get('jobs', r.get('jobs', [])):
        for leg in job.get('legs') or []:
            steps, marks, ut, notes = [], {}, {}, []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), d.norm_status(st.get('conclusion') or st.get('status')),
                              st.get('reason', ''), st.get('mode', '')])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                        line = d.ANSI.sub('', line).rstrip('\r\n')
                        mm = d.MARK.match(line)
                        if mm:
                            marks[mm.group(1)] = mm.group(2)
                        mu = UT.match(line)
                        if mu:
                            ut[mu.group(1)] = mu.group(2)
                        if 'lci' in line and NOTE.search(line):
                            notes.append(line.strip()[-260:])
            res['legs'][job['key'].split('/')[0] + '/' + leg.get('name', job['id'])] = {
                'conclusion': d.norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                'mode': leg.get('mode', ''), 'error': str(leg.get('error') or '')[:300],
                'steps': steps, 'markers': marks, 'ut': ut, 'notes': notes}
    return res


def local(fx, build, lci, root, extra=()):
    """Runs on the host where it is called (Windows python or WSL python3)."""
    m = json.load(open(os.path.join(d.ROOT, 'out', fx, 'vz-meta.json')))
    shas, branch = [c['sha'] for c in m['commits']], m['branch']
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        os.environ[k] = os.path.join(root, sub)
        os.makedirs(os.environ[k], exist_ok=True)
    os.environ.update(GITENV)
    work = os.path.join(root, 'work', fx)
    if os.path.exists(work):
        d.rmtree_rw(work)
    os.makedirs(os.path.dirname(work), exist_ok=True)
    subprocess.run(['git'] + vz.PC + ['clone', '-q', '--branch', branch, d.URL, work], check=True)
    ver = subprocess.run([lci, 'version'], capture_output=True, text=True).stdout.strip()
    plan = [('c1-cold', 0, []), ('c1-warm', 0, []), ('c2', 1, []), ('c3', 2, []), ('c3-nocache', 2, ['--no-cache'])]
    runs = []
    for label, i, args in plan:
        subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', branch, shas[i]], check=True)
        subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
        subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + branch], capture_output=True)
        mem = mem_gate()
        cmd = [lci, 'run', '--json', '--os-policy', 'strict', '--parallel', '1'] + list(extra) + args
        t0 = time.time()
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
        r = parse(p.stdout)
        r.update({'label': label, 'commit': i + 1, 'sha': shas[i], 'args': args, 'exit': p.returncode,
                  'seconds': round(time.time() - t0, 1), 'free_mb': mem})
        if p.stderr.strip():
            r['stderr'] = p.stderr[-600:]
        runs.append(r)
        print(build, label, 'exit', p.returncode, 'sec', r['seconds'], 'reused', len(r['reused']), flush=True)
    return {'build': build, 'version': ver, 'host': sys.platform, 'runs': runs}


def win(build, fx, *extra):
    lci = os.path.join(TEMP, 'ut-bin', 'lci.exe') if build == 'main' else \
        os.path.expanduser('~/AppData/Local/Programs/lci/lci.exe')
    root = os.path.join(TEMP, 'ut-' + build)
    tc = os.path.join(root, 'tools')
    shared = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'lci', 'toolcache', 'node', '22.23.5')
    if not os.path.isdir(os.path.join(tc, 'node', '22.23.5')) and os.path.isdir(shared):
        shutil.copytree(shared, os.path.join(tc, 'node', '22.23.5'), symlinks=True)
        if os.path.exists(shared + '.complete'):
            open(os.path.join(tc, 'node', '22.23.5.complete'), 'w').close()
    os.environ['PATH'] = os.path.dirname(lci) + os.pathsep + os.environ['PATH']
    res = local(fx, build, lci, root, extra)
    sfx = ''.join('-' + a.strip('-') for a in extra)
    json.dump(res, open(os.path.join(out_dir(fx), f'{build}-windows{sfx}.json'), 'w', encoding='utf-8'), indent=1)


def linux(build, fx):
    od = out_dir(fx)
    script = os.path.join(od, f'{build}-linux.sh')
    src = d.wsl_path(os.path.join(TEMP, 'ut-bin', 'lci-linux'))
    lci = '/tmp/ut-bin/lci' if build == 'main' else '$HOME/.local/bin/lci'
    with open(script, 'w', newline='\n') as f:
        f.write('#!/bin/bash\n')
        f.write(f"[ -x /tmp/ut-bin/lci ] || {{ mkdir -p /tmp/ut-bin && cp '{src}' /tmp/ut-bin/lci && chmod +x /tmp/ut-bin/lci; }}\n")
        f.write('export PATH="%s:%s"\n' % (os.path.dirname(lci) if build == 'main' else '$HOME/.local/bin', d.LINUX_PATH))
        f.write('cd /var/tmp\n')
        f.write("python3 '%s' _linux %s %s \"%s\" '%s'\n" % (d.wsl_path(os.path.abspath(__file__)), build, fx, lci,
                                                         d.wsl_path(os.path.join(od, f'{build}-linux.json'))))
    mem_gate()
    subprocess.run(['wsl', '-d', d.DISTRO, 'bash', d.wsl_path(script)], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def _linux(build, fx, lci, out):
    root = '/var/tmp/ut-' + build
    shared = os.path.expanduser('~/.cache/lci/toolcache/node/22.23.5')
    dst = os.path.join(root, 'tools', 'node', '22.23.5')
    if not os.path.isdir(dst) and os.path.isdir(shared):
        shutil.copytree(shared, dst, symlinks=True)
        if os.path.exists(shared + '.complete'):
            open(dst + '.complete', 'w').close()
    res = local(fx, build, lci, root)
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)


def gh_legs(fx, i):
    p = os.path.join(d.ROOT, 'out', f'{fx}@c{i}', 'gh.json')
    if not os.path.exists(p):
        return None
    g = json.load(open(p, encoding='utf-8'))
    out = {}
    for j in g.get('jobs', g if isinstance(g, list) else []):
        out[j.get('name')] = j
    return out


def show(fx, only=None):
    od = out_dir(fx)
    for fn in sorted(os.listdir(od)):
        if not fn.endswith('.json') or (only and only not in fn):
            continue
        res = json.load(open(os.path.join(od, fn), encoding='utf-8'))
        print('=====', fn, res.get('version', '')[:60])
        for r in res['runs']:
            print(f"--- {r['label']} exit={r['exit']} ok={r.get('ok')} sec={r['seconds']} reused={json.dumps(r['reused'])[:160]}"
                  f" summary={r['summary']} err={str(r['error'])[:200]}")
            for w in r['warnings']:
                print('   W', w[:300])
            for name, leg in sorted(r['legs'].items()):
                if leg['reason'] == 'skip:os-mismatch':
                    continue
                modes = ','.join(s[3] or '-' for s in leg['steps'])
                print(f"   {name:38s} {leg['conclusion']:8s} {leg['mode'] or '-':9s} {leg['reason'][:30]:30s} steps[{modes}]"
                      f" {json.dumps(leg['markers'])} {json.dumps(leg['ut'])}")
                for n in leg['notes']:
                    print('      note', n[:240])


def cmp(fx):
    """Leg conclusion and markers of each executed/reused lci leg vs the GitHub job of the same commit."""
    od = out_dir(fx)
    for fn in sorted(os.listdir(od)):
        if not fn.endswith('.json'):
            continue
        res = json.load(open(os.path.join(od, fn), encoding='utf-8'))
        nd = 0
        for r in res['runs']:
            g = json.load(open(os.path.join(d.ROOT, 'out', f"{fx}@c{r['commit']}", 'gh.json'), encoding='utf-8'))['jobs']
            for name, leg in sorted(r['legs'].items()):
                if leg['reason'] == 'skip:os-mismatch':
                    continue
                gj = g.get(name)
                if gj is None:
                    print(fn, r['label'], name, 'NO GITHUB JOB')
                    nd += 1
                    continue
                if leg['conclusion'] != gj['conclusion']:
                    print(fn, r['label'], name, 'conclusion lci', leg['conclusion'], leg['reason'], 'gh', gj['conclusion'])
                    nd += 1
                if leg['mode'] in ('cached', 'duplicate'):
                    continue
                for k, v in gj.get('markers', {}).items():
                    if leg['markers'].get(k) != v:
                        print(fn, r['label'], name, 'marker', k, 'lci', leg['markers'].get(k), 'gh', v)
                        nd += 1
        print(fn, 'diffs', nd)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == '_linux':
        _linux(*sys.argv[2:6])
    elif cmd == 'win':
        win(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif cmd == 'linux':
        linux(sys.argv[2], sys.argv[3])
    elif cmd == 'show':
        show(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
