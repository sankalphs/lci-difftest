#!/usr/bin/env python3
"""UD driver: freshness of lci's remote action / reusable workflow cache against GitHub.

  ud_tool.py state <N>            build state N of fx/ud-act, fx/ud-wf and the fxtag-ud-* tags; force-push
  ud_tool.py round <tag> <fixture> <workflow.yml> [--fresh] [--no-cache] [--skip-linux] [--skip-gh] [--gitcfg=key=value]
        dispatch the fixture workflow on GitHub, run lci on Windows and WSL in persistent clones
        (%TEMP%/ud/w-<fixture>, ~/ud/w-<fixture>) with private LCI_ACTIONS_DIR (%TEMP%/ud/actions, ~/ud/actions),
        wait for GitHub, write out/ud-rounds/<tag>.json and print a comparison.
        --gitcfg=key=value gives lci's git one more config (fault injection, finding 1: protocol.https.allow=never).
  ud_tool.py cmp <tag>            print the comparison again
  ud_tool.py cleanup              delete the fxtag-ud-* tags on GitHub (branches fx/ud-* stay for the repros)
Markers: DIFF::<key>_<Linux|Windows>=<value>; each side compares the keys of its OS.
"""
import calendar, json, os, re, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sankalphs/lci-difftest'
URL = 'https://github.com/' + REPO + '.git'
TMP = os.path.join(tempfile.gettempdir(), 'ud')
SRC = os.path.join(TMP, 'src')
STATE = os.path.join(ROOT, 'findings', 'ud_state.json')
ROUNDS = os.path.join(ROOT, 'out', 'ud-rounds')
DISTRO = 'Ubuntu-26.04'
LINUX_PATH = '$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
GENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
            GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid',
            GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
TS = re.compile(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ')
DL = re.compile(r"Download action repository '([^']+)' \(SHA:([0-9a-fA-F]+)\)")
ERR = re.compile(r'##\[error\](.*)')


def git(*a, inp=None):
    return subprocess.run(['git', '-C', SRC] + list(a), check=True, capture_output=True, text=True, env=GENV,
                          input=inp).stdout.strip()


def load_state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def save_state(st):
    json.dump(st, open(STATE, 'w'), indent=1)


# ---------- action / workflow sources ----------

def a_action(v):
    return ('name: ud-a\ninputs:\n  key:\n    required: true\nruns:\n  using: composite\n  steps:\n'
            '    - shell: bash\n'
            f'      run: echo "DIFF::${{{{ inputs.key }}}}=a-{v}/$(cat "$GITHUB_ACTION_PATH/ver.txt")"\n')


def n_node(v):
    return ('name: ud-n\ninputs:\n  key:\n    required: true\nruns:\n  using: node20\n  main: index.js\n',
            "const fs = require('fs'), p = require('path');\n"
            f"console.log('DIFF::' + process.env.INPUT_KEY + '=n-{v}/' + fs.readFileSync(p.join(__dirname, 'ver.txt'), 'utf8').trim());\n")


def n_comp(v):
    return ('name: ud-n\ninputs:\n  key:\n    required: true\nruns:\n  using: composite\n  steps:\n'
            '    - shell: bash\n'
            f'      run: echo "DIFF::${{{{ inputs.key }}}}=ncomp-{v}/$(cat "$GITHUB_ACTION_PATH/ver.txt")"\n')


def nest_action(v):
    return ('name: ud-nest\ninputs:\n  key:\n    required: true\nruns:\n  using: composite\n  steps:\n'
            '    - shell: bash\n'
            f'      run: echo "DIFF::${{{{ inputs.key }}}}_self=nest-{v}"\n'
            '    - uses: sankalphs/lci-difftest/ud/a@fxtag-ud-lw\n'
            '      with:\n        key: ${{ inputs.key }}_inner\n')


def act_files(n):
    v = 'v%d' % n
    f = {}
    if n >= 3:
        f['ud/a/action.yaml'] = a_action(v)
        f['ud/n/action.yml'] = n_comp(v)
    else:
        f['ud/a/action.yml'] = a_action(v)
        f['ud/n/action.yml'], f['ud/n/index.js'] = n_node(v)
    f['ud/a/ver.txt'] = 'file-' + v
    f['ud/n/ver.txt'] = 'file-' + v
    f['ud/nest/action.yml'] = nest_action(v)
    f['README.md'] = 'difftest UD action source, state %d\n' % n
    return f


def wf_files(n, lib_v, lib2_v):
    lib = ('name: ud-lib\non:\n  workflow_call:\n    inputs:\n      os:\n        type: string\n        required: true\n'
           'jobs:\n  lib:\n    runs-on: ${{ inputs.os }}\n    steps:\n      - uses: actions/checkout@v4\n'
           '      - uses: ./.github/actions/udloc\n'
           '      - shell: bash\n'
           f'        run: echo "DIFF::lib_$RUNNER_OS={lib_v}"\n'
           '  nested:\n    uses: ./.github/workflows/ud-lib2.yml\n    with:\n      os: ${{ inputs.os }}\n')
    lib2 = ('name: ud-lib2\non:\n  workflow_call:\n    inputs:\n      os:\n        type: string\n        required: true\n'
            'jobs:\n  lib2:\n    runs-on: ${{ inputs.os }}\n    steps:\n      - shell: bash\n'
            f'        run: echo "DIFF::lib2_$RUNNER_OS={lib2_v}"\n')
    loc = ('name: udloc-wfrepo\nruns:\n  using: composite\n  steps:\n    - shell: bash\n'
           f'      run: echo "DIFF::loc_$RUNNER_OS=wfrepo-{lib_v}"\n')
    return {'.github/workflows/ud-lib.yml': lib, '.github/workflows/ud-lib2.yml': lib2,
            '.github/actions/udloc/action.yml': loc, 'README.md': 'difftest UD workflow source %d\n' % n}


def commit(files, parent, msg):
    """Make a commit with exactly these files (parent or orphan); return its sha."""
    if parent:
        git('checkout', '-q', '--detach', parent)
    else:
        git('checkout', '-q', '--orphan', 'tmp-%d' % int(time.time() * 1000))
    git('rm', '-rqf', '--ignore-unmatch', '.')
    for rel, text in files.items():
        p = os.path.join(SRC, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', newline='\n', encoding='utf-8').write(text)
    git('add', '-A')
    git('commit', '-qm', msg)
    return git('rev-parse', 'HEAD')


def push(*refspecs):
    for attempt in range(3):
        try:
            subprocess.run(['git', '-C', SRC, 'push', '-q', '--force', URL] + list(refspecs), check=True, env=GENV)
            return
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(10)


def tag(name, sha, annotated):
    if annotated:
        git('tag', '-f', '-a', '-m', 'ud ' + name + ' ' + sha[:8] + ' ' + str(time.time()), name, sha)
    else:
        git('tag', '-f', name, sha)
    return git('rev-parse', 'refs/tags/' + name)


def ensure_src():
    if not os.path.isdir(os.path.join(SRC, '.git')):
        os.makedirs(SRC, exist_ok=True)
        subprocess.run(['git', 'init', '-q', SRC], check=True)
        git('config', 'core.autocrlf', 'false')


def state(n):
    ensure_src()
    st = load_state()
    acts, wfs = st.setdefault('act', {}), st.setdefault('wf', {})
    if n == 1:
        acts['1'] = commit(act_files(1), None, 'ud act state 1')
        wfs['1'] = commit(wf_files(1, 'wf-v1', 'wf2-v1'), None, 'ud wf state 1')
        act, wf = acts['1'], wfs['1']
        lw, an = tag('fxtag-ud-lw', act, False), tag('fxtag-ud-an', act, True)
        push(act + ':refs/heads/fx/ud-act', wf + ':refs/heads/fx/ud-wf', act + ':refs/heads/fx/ud-keep1',
             wf + ':refs/heads/fx/ud-keepw1', 'refs/tags/fxtag-ud-lw', 'refs/tags/fxtag-ud-an')
    elif n == 2:
        acts['2'] = commit(act_files(2), acts['1'], 'ud act state 2')
        wfs['2'] = commit(wf_files(2, 'wf-v1', 'wf2-v2'), wfs['1'], 'ud wf state 2 (lib2 only)')
        act, wf = acts['2'], wfs['2']
        lw, an = tag('fxtag-ud-lw', act, False), tag('fxtag-ud-an', act, True)
        push(act + ':refs/heads/fx/ud-act', wf + ':refs/heads/fx/ud-wf', 'refs/tags/fxtag-ud-lw', 'refs/tags/fxtag-ud-an')
    elif n == 3:
        acts['3'] = commit(act_files(3), acts['2'], 'ud act state 3 (action.yaml, node->composite)')
        wfs['3'] = commit(wf_files(3, 'wf-v3', 'wf2-v3'), wfs['2'], 'ud wf state 3')
        act, wf = acts['3'], wfs['3']
        lw, an = tag('fxtag-ud-lw', act, True), tag('fxtag-ud-an', act, False)  # types swap
        push(act + ':refs/heads/fx/ud-act', wf + ':refs/heads/fx/ud-wf', 'refs/tags/fxtag-ud-lw', 'refs/tags/fxtag-ud-an')
    elif n == 4:
        # force-push back to state 1 (A -> B -> A); lw deleted; an -> state 1 lightweight
        act, wf = acts['1'], wfs['1']
        an = tag('fxtag-ud-an', act, False)
        lw = None
        push(act + ':refs/heads/fx/ud-act', wf + ':refs/heads/fx/ud-wf', 'refs/tags/fxtag-ud-an')
        subprocess.run(['git', '-C', SRC, 'push', '-q', URL, ':refs/tags/fxtag-ud-lw'], env=GENV)
    else:
        raise SystemExit('unknown state')
    st['current'] = n
    st.setdefault('history', []).append({'state': n, 'time': time.time(), 'act': act, 'wf': wf, 'lw': lw, 'an': an})
    save_state(st)
    print('state', n, 'act', act[:10], 'wf', wf[:10], 'lw', lw and lw[:10], 'an', an[:10])
    print(subprocess.run(['git', 'ls-remote', URL, 'refs/heads/fx/ud-*', 'refs/tags/fxtag-ud-*'],
                         capture_output=True, text=True).stdout)


# ---------- rounds ----------

def api(path):
    return json.loads(subprocess.run(['gh', 'api', path], check=True, capture_output=True, text=True).stdout)


def wsl_path(p):
    p = os.path.abspath(p).replace('\\', '/')
    return '/mnt/' + p[0].lower() + p[2:]


def run_win(fixture, out, extra, pb=None):
    subprocess.run([sys.executable, os.path.join(ROOT, 'findings', 'ud_local.py'), os.path.join(TMP, 'w-' + fixture),
                    'fx/' + fixture, out, os.path.join(TMP, 'actions')] + extra, check=False,
                   env=dict(os.environ, **({'UD_GITCFG': pb} if pb else {})))


def run_linux(fixture, out, extra, pb=None):
    script = os.path.join(TMP, 'run_linux.sh')
    args = ' '.join("'" + a + "'" for a in extra)
    open(script, 'w', newline='\n').write(
        f'export PATH={LINUX_PATH}\ncd ~\n' + (f"export UD_GITCFG='{pb}'\n" if pb else '') +
        f"python3 '{wsl_path(os.path.join(ROOT, 'findings', 'ud_local.py'))}' ~/ud/w-{fixture} 'fx/{fixture}' "
        f"'{wsl_path(out)}' ~/ud/actions {args}\n")
    subprocess.run(['wsl', '-d', DISTRO, '--cd', '~', '-e', 'bash', wsl_path(script)], check=False,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def gh_dispatch(wf, branch):
    t0 = time.time()
    subprocess.run(['gh', 'workflow', 'run', wf, '-R', REPO, '--ref', branch], check=True)
    return t0


def gh_collect(wf, branch, t0, timeout=1800):
    run = None
    while time.time() - t0 < timeout:
        runs = api(f'repos/{REPO}/actions/workflows/{wf}/runs?event=workflow_dispatch&branch={branch}&per_page=10')['workflow_runs']
        cand = [r for r in runs if calendar.timegm(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ')) >= t0 - 30]
        if cand:
            run = min(cand, key=lambda r: r['created_at'])
            if run['status'] == 'completed':
                break
        time.sleep(15)
    res = {'run': run and run['html_url'], 'run_id': run and run['id'], 'conclusion': run and run['conclusion'],
           'jobs': {}, 'markers': {}, 'downloads': []}
    if not run:
        return res
    for j in api(f'repos/{REPO}/actions/runs/{run["id"]}/jobs?per_page=100')['jobs']:
        log = ''
        if j.get('conclusion') not in ('skipped', None):
            p = subprocess.run(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'], capture_output=True,
                               text=True, encoding='utf-8', errors='replace')
            log = p.stdout
        errs = []
        for line in log.splitlines():
            line = TS.sub('', line.rstrip('\r'))
            m = MARK.match(line)
            if m:
                res['markers'][m.group(1)] = m.group(2)
            d = DL.search(line)
            if d:
                res['downloads'].append([j['name'], d.group(1), d.group(2)])
            e = ERR.search(line)
            if e:
                errs.append(e.group(1)[:200])
        res['jobs'][j['name']] = {'conclusion': j['conclusion'], 'errors': errs, 'url': j['html_url']}
    return res


def round_(tag, fixture, wf, flags):
    os.makedirs(ROUNDS, exist_ok=True)
    extra = ['--parallel', '1'] + (['--fresh'] if '--fresh' in flags else []) + (['--no-cache'] if '--no-cache' in flags else [])
    st = load_state()
    t0 = None if '--skip-gh' in flags else gh_dispatch(wf, 'fx/' + fixture)
    wo, lo = os.path.join(ROUNDS, tag + '.win.json'), os.path.join(ROUNDS, tag + '.linux.json')
    pb = next((f.split('=', 1)[1] for f in flags if f.startswith('--gitcfg=')), None)
    run_win(fixture, wo, extra, pb)
    if '--skip-linux' not in flags:
        run_linux(fixture, lo, extra, pb)
    gh = gh_collect(wf, 'fx/' + fixture, t0) if t0 else {}
    res = {'tag': tag, 'fixture': fixture, 'state': st.get('current'), 'refs': st.get('history', [])[-1:],
           'gh': gh, 'win': json.load(open(wo)) if os.path.exists(wo) else None,
           'linux': json.load(open(lo)) if os.path.exists(lo) and '--skip-linux' not in flags else None}
    json.dump(res, open(os.path.join(ROUNDS, tag + '.json'), 'w', encoding='utf-8'), indent=1)
    cmp(tag)


def cmp(tag):
    res = json.load(open(os.path.join(ROUNDS, tag + '.json'), encoding='utf-8'))
    gh = res.get('gh') or {}
    print('== round', tag, 'state', res.get('state'), 'gh', gh.get('run'), gh.get('conclusion'))
    for name, j in sorted((gh.get('jobs') or {}).items()):
        print('  gh job %-45s %s %s' % (name, j['conclusion'], '; '.join(j['errors'])[:200]))
    for n, r, s in gh.get('downloads') or []:
        print('  gh dl', n, r, s[:10])
    for side, osn in (('win', 'Windows'), ('linux', 'Linux')):
        loc = res.get(side)
        if not loc:
            continue
        print('  --', side, 'exit', loc.get('exit'), 'ok', loc.get('ok'), 'error', loc.get('error'))
        for rr in loc.get('remote') or []:
            print('    remote %s/%s@%s %s cached=%s offline=%s' % (rr.get('owner'), rr.get('repo'), rr.get('ref'),
                                                                 (rr.get('sha') or '')[:10], rr.get('cached'), rr.get('offline')))
        lm = {}
        for name, leg in sorted(loc['legs'].items()):
            lm.update(leg.get('markers') or {})
            bad = [s for s in leg.get('steps') or [] if s[1] not in ('success', 'skipped')]
            print('    leg %-50s %s mode=%s cached_from=%s %s %s' % (name, leg.get('status'), leg.get('mode'),
                  (leg.get('cached_from') or '')[:30], leg.get('reason', ''), (bad and str(bad)[:300]) or ''))
        for g in loc.get('gaps') or []:
            print('    gap', json.dumps(g)[:300])
        keys = sorted(k for k in set(gh.get('markers', {})) | set(lm) if k.endswith('_' + osn) or ('_' + osn + '_') in k)
        for k in keys:
            a, b = gh.get('markers', {}).get(k), lm.get(k)
            print('    %s %-30s gh=%-22s lci=%s' % ('  ' if a == b else '!!', k, a, b))


def cleanup():
    out = subprocess.run(['git', 'ls-remote', URL, 'refs/tags/fxtag-ud-*'], capture_output=True, text=True).stdout
    refs = [l.split('\t')[1] for l in out.splitlines() if '\t' in l and not l.endswith('^{}')]
    if refs:
        subprocess.run(['git', 'push', URL] + [':' + r for r in refs], env=GENV)
    print('deleted', refs)


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'state':
        state(int(sys.argv[2]))
    elif c == 'round':
        round_(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    elif c == 'cmp':
        cmp(sys.argv[2])
    elif c == 'cleanup':
        cleanup()
