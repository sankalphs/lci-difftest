#!/usr/bin/env python3
"""QQ driver: push event payload shapes, lci (Windows + WSL) vs GitHub Actions.

Usage (from anywhere, Windows host python):
    python qq_tool.py run <shape>...   # git ops, lci win + wsl (before the push), push, record
    python qq_tool.py gh <shape>...    # wait for the GitHub runs of recorded shapes, collect markers
    python qq_tool.py cmp <shape>...   # print marker diffs
    python qq_tool.py cleanup          # delete fx/qq-* branches, qq-* tags, scratch repos

Scratch repo: %TEMP%/qq-scratch/r (origin = sankalphs/lci-difftest). State: %TEMP%/qq-scratch/state.json.
Outputs: D:/Coding/lci-difftest/out/qq-<shape>/{windows,linux,gh}.json.
lci reads `before` only from refs/remotes/origin/<branch> (no upstream config, no reflog); a tag run
(`--tag`) reads the remote tag with ls-remote. Each shape runs lci before its push.
"""
import json
import os
import re
import subprocess
import sys
import time

SCR = os.path.join(os.environ['TEMP'], 'qq-scratch')
R = os.path.join(SCR, 'r')
STATE = os.path.join(SCR, 'state.json')
OUT = r'D:\Coding\lci-difftest\out'
REPO = 'sankalphs/lci-difftest'
URL = 'https://github.com/' + REPO + '.git'
WSLPY = '/mnt/d/Coding/lci-difftest/findings/qq_wsl.py'
DISTRO = 'Ubuntu-26.04'
LINUX_PATH = '$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
GENV = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')

P = ('QQ Pusher', 'qq@example.invalid')
A = ('QQ Author', 'qq.author@example.invalid')
C = ('QQ Committer', 'qq.committer@example.invalid')

WF = r'''name: qq-payload
on:
  push:
    branches: ['fx/qq-**']
    tags: ['qq-*']
jobs:
  show:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    timeout-minutes: 2
    steps:
      - name: payload
        shell: bash
        timeout-minutes: 1
        env:
          QQ_X_headmsg: ${{ toJSON(github.event.head_commit.message) }}
          QQ_X_msgs: ${{ toJSON(github.event.commits.*.message) }}
          QQ_X_added: ${{ toJSON(github.event.commits.*.added) }}
          QQ_X_removed: ${{ toJSON(github.event.commits.*.removed) }}
          QQ_X_modified: ${{ toJSON(github.event.commits.*.modified) }}
          QQ_X_ids: ${{ join(github.event.commits.*.id, ',') }}
          QQ_X_ts: ${{ github.event.head_commit.timestamp }}
          QQ_X_author: ${{ github.event.head_commit.author.name }}
          QQ_X_committer: ${{ github.event.head_commit.committer.name }}
          QQ_X_distinct: ${{ github.event.head_commit.distinct }}
          QQ_X_base_ref: ${{ github.event.base_ref }}
        run: |
          echo "DIFF::e_before=${{ github.event.before }}"
          echo "DIFF::e_after=${{ github.event.after }}"
          echo "DIFF::e_created=${{ github.event.created }}"
          echo "DIFF::e_deleted=${{ github.event.deleted }}"
          echo "DIFF::e_forced=${{ github.event.forced }}"
          echo "DIFF::e_ref=${{ github.event.ref }}"
          echo "DIFF::e_head_id=${{ github.event.head_commit.id }}"
          echo "DIFF::g_sha=${{ github.sha }}"
          echo "DIFF::g_ref=${{ github.ref }}"
          echo "DIFF::g_ref_name=${{ github.ref_name }}"
          echo "DIFF::g_ref_type=${{ github.ref_type }}"
          if python3 -c 1 >/dev/null 2>&1; then P=python3; else P=python; fi
          $P - <<'PYEOF'
          import json, os
          def out(k, v):
              print('DIFF::%s=%s' % (k, json.dumps(v, ensure_ascii=True, separators=(',', ':'), sort_keys=True)))
          for k in sorted(os.environ):
              if k.upper().startswith('QQ_X_'):
                  out('x_' + k[5:].lower(), os.environ[k])
          ev = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8'))
          pre = 'https://github.com/sankalphs/lci-difftest/'
          def rel(u):
              return u[len(pre):] if isinstance(u, str) and u.startswith(pre) else u
          def mail(e):
              return e if (e is None or str(e).endswith('.invalid')) else '<redacted>'
          for k in ('before', 'after', 'created', 'deleted', 'forced', 'base_ref', 'ref'):
              out('ev_' + k, ev.get(k, '<absent>'))
          out('ev_compare', rel(ev.get('compare', '<absent>')))
          def commit(c):
              if not isinstance(c, dict):
                  return c
              d = {}
              for k, v in c.items():
                  if k in ('author', 'committer') and isinstance(v, dict):
                      d[k] = {'name': v.get('name'), 'email': mail(v.get('email'))}
                  elif k == 'url':
                      d[k] = rel(v)
                  else:
                      d[k] = v
              return d
          h = ev.get('head_commit', '<absent>')
          out('head_keys', sorted(h.keys()) if isinstance(h, dict) else h)
          if isinstance(h, dict):
              for k, v in sorted(commit(h).items()):
                  out('head_' + k, v)
          cs = ev.get('commits', '<absent>')
          out('ncommits', len(cs) if isinstance(cs, list) else cs)
          if isinstance(cs, list):
              for i, c in enumerate(cs):
                  out('c%d' % i, commit(c))
          PYEOF
'''


def g(*a, env=None, inp=None, check=True, cwd=R):
    p = subprocess.run(['git', '-C', cwd] + list(a), capture_output=True, env=env or GENV, input=inp)
    if check and p.returncode:
        raise RuntimeError('git %s: %s' % (a, p.stderr.decode('utf-8', 'replace')))
    return p.stdout.decode('utf-8', 'replace').strip()


def ident(author=P, committer=P, adate=None, cdate=None):
    e = dict(GENV, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1],
             GIT_COMMITTER_NAME=committer[0], GIT_COMMITTER_EMAIL=committer[1])
    if adate:
        e['GIT_AUTHOR_DATE'] = adate
    if cdate:
        e['GIT_COMMITTER_DATE'] = cdate
    return e


def write(rel, text):
    p = os.path.join(R, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def rm(rel):
    g('rm', '-q', rel)


def commit(msg, author=P, committer=P, adate=None, cdate=None, extra=(), msgbytes=None, envx=None):
    """git commit -F <file>; msgbytes gives raw bytes (verbatim cleanup)."""
    g('add', '-A')
    mf = os.path.join(SCR, 'msg.txt')
    with open(mf, 'wb') as f:
        f.write(msgbytes if msgbytes is not None else msg.encode('utf-8'))
    e = ident(author, committer, adate, cdate)
    e.update(envx or {})
    g('commit', '-q', '-F', mf, *extra, env=e)
    return g('rev-parse', 'HEAD')


def push(*refspecs, force=False):
    args = ['push', '-q', 'origin'] + list(refspecs)
    if force:
        args.insert(2, '--force')
    for i in range(3):
        try:
            g(*args)
            return
        except RuntimeError:
            if i == 2:
                raise
            time.sleep(5)


def load():
    return json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}


def save(st):
    json.dump(st, open(STATE, 'w', encoding='utf-8'), indent=1)


def free_mb():
    o = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True).stdout.strip()
    try:
        return int(o)
    except ValueError:
        return 99999


def wait_mem():
    t0 = time.time()
    while True:
        m = free_mb()
        if m >= 1500:
            if time.time() - t0 > 1:
                print('  memory ok after %ds: %d MB' % (time.time() - t0, m), flush=True)
            return
        print('  low commit memory %d MB, waiting' % m, flush=True)
        time.sleep(20)


def parse_lci(stdout, out):
    res = {'exit': None, 'markers': {}, 'legs': {}, 'warnings': None, 'error': None}
    try:
        envl = json.loads(stdout)
    except Exception:
        res['error'] = 'bad json: ' + stdout[-800:]
        return res
    res['error'] = envl.get('error')
    r = envl.get('result') or {}
    res['warnings'] = r.get('warnings')
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    for job in full.get('jobs', r.get('jobs', [])):
        for leg in job.get('legs') or []:
            marks = {}
            for stp in leg.get('steps') or []:
                lp = os.path.join(log_dir, stp.get('log') or '')
                if stp.get('log') and os.path.isfile(lp):
                    for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                        m = MARK.match(line.strip('\r'))
                        if m:
                            marks[m.group(1)] = m.group(2)
            res['legs'][leg.get('name', job.get('id'))] = {'status': leg.get('status'), 'n': len(marks)}
            for k, v in marks.items():
                res['markers'].setdefault(k, v)
    return res


def lci_both(shape, branch, tag=None):
    od = os.path.join(OUT, 'qq-' + shape)
    os.makedirs(od, exist_ok=True)
    sha = g('rev-parse', 'HEAD')
    extra = ['--tag', tag] if tag else []
    wait_mem()
    p = subprocess.run(['lci', 'run', '--json', '--parallel', '1', '--no-cache'] + extra, cwd=R,
                       capture_output=True, text=True, encoding='utf-8', errors='replace', env=GENV)
    res = parse_lci(p.stdout, None)
    res['exit'] = p.returncode
    res['cmd'] = 'lci run --json --parallel 1 --no-cache ' + ' '.join(extra)
    json.dump(res, open(os.path.join(od, 'windows.json'), 'w', encoding='utf-8'), indent=1)
    print('  win exit', p.returncode, 'markers', len(res['markers']), res['error'] or '', flush=True)
    wait_mem()
    src = '/mnt/' + R[0].lower() + R[2:].replace('\\', '/')
    outw = '/mnt/d/Coding/lci-difftest/out/qq-' + shape + '/linux.json'
    args = ' '.join("'" + a + "'" for a in extra)
    cmd = (f'export PATH={LINUX_PATH}; cd ~ || exit 1; python3 {WSLPY} "{src}" "{branch or "-"}" {sha} "{outw}" {args}')
    sp = os.path.join(SCR, 'wsl_run.sh')
    with open(sp, 'w', newline='\n') as f:
        f.write(cmd + '\n')
    wsp = '/mnt/' + sp[0].lower() + sp[2:].replace('\\', '/')
    e = dict(os.environ, MSYS_NO_PATHCONV='1')
    w = subprocess.run(['wsl', '-d', DISTRO, '--cd', '~', '-e', 'bash', wsp], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=e)
    try:
        lr = json.load(open(os.path.join(od, 'linux.json'), encoding='utf-8'))
        print('  wsl exit', lr['exit'], 'markers', len(lr['markers']), lr['error'] or '', flush=True)
    except Exception:
        print('  wsl failed', w.returncode, w.stdout[-400:], w.stderr[-400:], flush=True)


def record(st, shape, ref, sha, kind='branch'):
    st.setdefault('shapes', {})[shape] = {'ref': ref, 'sha': sha, 'kind': kind, 'pushed': time.time()}
    save(st)


# ---------------------------------------------------------------- shapes
def setup(st):
    if os.path.isdir(os.path.join(R, '.git')):
        return
    os.makedirs(R, exist_ok=True)
    subprocess.run(['git', 'init', '-q', '-b', 'fx/qq-base', R], check=True)
    g('config', 'core.autocrlf', 'false')
    g('remote', 'add', 'origin', URL)
    write('.github/workflows/qq-payload.yml', WF)
    write('keep.txt', 'keep\n')
    write('mod.txt', 'mod v1\n')
    write('del.txt', 'delete me\n')
    write('dir/x.txt', 'x\n')
    write('ren.txt', 'rename me, a long enough body so git sees a rename\n' * 5)


def shape_root(st):
    """New branch fx/qq-base whose only commit is a root commit."""
    setup(st)
    sha = commit('qq base', cdate='2026-12-15T10:00:00+00:00', adate='2026-12-15T10:00:00+00:00')
    lci_both('root', 'fx/qq-base')
    push('fx/qq-base')
    record(st, 'root', 'fx/qq-base', sha)
    st['B0'] = sha
    save(st)


def shape_known(st):
    """New branch fx/qq-one at B0, which fx/qq-base already has (no new commit)."""
    g('checkout', '-q', '-B', 'fx/qq-one', st['B0'])
    lci_both('known', 'fx/qq-one')
    push('fx/qq-one')
    record(st, 'known', 'fx/qq-one', st['B0'])


def shape_one(st):
    """One commit on existing fx/qq-one: add/remove/modify/rename, author != committer, odd dates."""
    g('checkout', '-q', 'fx/qq-one')
    write('mod.txt', 'mod v2\n')
    rm('del.txt')
    write('new.txt', 'new\n')
    write('dir/sub/y.txt', 'y\n')
    g('mv', 'ren.txt', 'renamed.txt')
    sha = commit('qq one: subject line\n\nbody line 1\nbody line 2\n', author=A, committer=C,
                 adate='1999-12-31T23:59:59-11:00', cdate='2040-06-15T12:00:00+05:45')
    lci_both('one', 'fx/qq-one')
    push('fx/qq-one')
    record(st, 'one', 'fx/qq-one', sha)


def shape_three(st):
    """fx/qq-three (pushed at B0 first), then 3 commits at once: non-ASCII, empty, odd offsets."""
    g('checkout', '-q', '-B', 'fx/qq-three', st['B0'])
    push('fx/qq-three')
    write('t1.txt', '1\n')
    t1 = commit('qq drei: \u00dcn\u00efc\u00f6d\u00e9 \u2014 \u65e5\u672c\u8a9e \u2713 \U0001F600',
                cdate='1767225600 +1400', adate='1767225600 +1400')
    write('t2.txt', '2\n')
    commit('', extra=('--allow-empty-message',), cdate='1767229200 -1200', adate='1767229200 -1200')
    write('t3.txt', '3\n')
    sha = commit('qq three: tail  \t\n\n', cdate='1767232800 -0000', adate='1767232800 -0000')
    st['T1'] = t1
    lci_both('three', 'fx/qq-three')
    push('fx/qq-three')
    record(st, 'three', 'fx/qq-three', sha)


def shape_force(st):
    """fx/qq-force pushed at B0+X, then reset to B0 + F1, F2 and force-pushed."""
    g('checkout', '-q', '-B', 'fx/qq-force', st['B0'])
    write('x.txt', 'x\n')
    commit('qq force old X')
    push('fx/qq-force')
    g('reset', '-q', '--hard', st['B0'])
    write('f1.txt', 'f1\n')
    commit('qq force F1')
    write('f2.txt', 'f2\n')
    rm('keep.txt')
    sha = commit('qq force F2')
    lci_both('force', 'fx/qq-force')
    push('fx/qq-force', force=True)
    record(st, 'force', 'fx/qq-force', sha)


def shape_rewind(st):
    """fx/qq-rewind pushed at B0+R1+R2, then force-pushed back to R1 (an ancestor)."""
    g('checkout', '-q', '-B', 'fx/qq-rewind', st['B0'])
    write('r1.txt', 'r1\n')
    r1 = commit('qq rewind R1')
    write('r2.txt', 'r2\n')
    commit('qq rewind R2')
    push('fx/qq-rewind')
    g('reset', '-q', '--hard', r1)
    lci_both('rewind', 'fx/qq-rewind')
    push('fx/qq-rewind', force=True)
    record(st, 'rewind', 'fx/qq-rewind', r1)


def shape_new(st):
    """New branch fx/qq-new from B0 with 2 new commits; future author date, past committer date."""
    g('checkout', '-q', '-B', 'fx/qq-new', st['B0'])
    write('n1.txt', 'n1\n')
    commit('qq new N1', author=A, adate='2099-01-01T00:00:00+00:00', cdate='1985-05-05T05:05:05+02:00')
    write('n2.txt', 'n2\n')
    sha = commit('qq new N2', adate='2001-01-01T00:00:00Z', cdate='2026-12-15T11:00:00-03:30')
    lci_both('new', 'fx/qq-new')
    push('fx/qq-new')
    record(st, 'new', 'fx/qq-new', sha)


def shape_merge(st):
    """fx/qq-merge at B0 (pushed); fx/qq-side = B0+S1 (pushed, late date); M1 (early date) + merge --no-ff side."""
    g('checkout', '-q', '-B', 'fx/qq-side', st['B0'])
    write('s1.txt', 's1\n')
    commit('qq side S1', adate='2030-01-01T00:00:00Z', cdate='2030-01-01T00:00:00Z')
    g('checkout', '-q', '-B', 'fx/qq-merge', st['B0'])
    push('fx/qq-side', 'fx/qq-merge')
    write('m1.txt', 'm1\n')
    commit('qq merge M1', adate='2020-01-01T00:00:00Z', cdate='2020-01-01T00:00:00Z')
    g('merge', '-q', '--no-ff', '-m', "Merge branch 'fx/qq-side' into fx/qq-merge\n\nmerge body", 'fx/qq-side',
      env=ident(adate='2026-06-01T00:00:00Z', cdate='2026-06-01T00:00:00Z'))
    sha = g('rev-parse', 'HEAD')
    lci_both('merge', 'fx/qq-merge')
    push('fx/qq-merge')
    record(st, 'merge', 'fx/qq-merge', sha)


def shape_msg(st):
    """fx/qq-msg (pushed at B0), then verbatim messages: leading blanks + CRLF + # line; latin-1 encoding."""
    g('checkout', '-q', '-B', 'fx/qq-msg', st['B0'])
    push('fx/qq-msg')
    write('g1.txt', 'g1\n')
    commit(None, msgbytes=b'\n\n  Lead line\r\nsecond line\r\n# hash line\n  \n', extra=('--cleanup=verbatim',))
    write('g2.txt', 'g2\n')
    commit(None, msgbytes='qq latin caf\u00e9 na\u00efve'.encode('latin-1'),
           envx={'GIT_CONFIG_COUNT': '2', 'GIT_CONFIG_KEY_1': 'i18n.commitEncoding',
                 'GIT_CONFIG_VALUE_1': 'ISO-8859-1'})
    sha = g('rev-parse', 'HEAD')
    lci_both('msg', 'fx/qq-msg')
    push('fx/qq-msg')
    record(st, 'msg', 'fx/qq-msg', sha)


def tag_run(st, shape, tag, sha, annotated=False, msg=None):
    g('checkout', '-q', '--detach', sha)
    if annotated:
        g('tag', '-a', tag, '-m', msg or ('qq annotated ' + tag), sha,
          env=ident(cdate='2026-12-15T12:00:00+00:00'))
    else:
        g('tag', tag, sha)
    lci_both(shape, None, tag=tag)
    push('refs/tags/' + tag)
    record(st, shape, tag, sha, kind='tag')


def shape_tagnew(st):
    """Lightweight tag qq-only on X0 = B0 + 1 commit that no branch has."""
    g('checkout', '-q', '--detach', st['B0'])
    write('x0.txt', 'x0\n')
    x0 = commit('qq tag-only X0')
    st['X0'] = x0
    tag_run(st, 'tagnew', 'qq-only', x0)


def shape_tagann(st):
    """Annotated tag qq-ann on the head of fx/qq-one."""
    tag_run(st, 'tagann', 'qq-ann', st['shapes']['one']['sha'], annotated=True)


def shape_tagmid(st):
    """Lightweight tag qq-mid on T1, inside fx/qq-three but not its head."""
    tag_run(st, 'tagmid', 'qq-mid', st['T1'])


def shape_tagtwo(st):
    """Lightweight tag qq-two on B0: head of fx/qq-base and of fx/qq-alias (pushed first)."""
    push(st['B0'] + ':refs/heads/fx/qq-alias')
    g('fetch', '-q', 'origin', 'refs/heads/fx/qq-alias:refs/remotes/origin/fx/qq-alias')
    tag_run(st, 'tagtwo', 'qq-two', st['B0'])


def shape_tagchain(st):
    """Annotated tag qq-chain on Z3 = B0 + Z1 + Z2 + Z3, commits that no branch or tag has."""
    g('checkout', '-q', '--detach', st['B0'])
    for i in (1, 2, 3):
        write('z%d.txt' % i, 'z\n')
        z = commit('qq chain Z%d' % i)
    tag_run(st, 'tagchain', 'qq-chain', z, annotated=True)


def shape_ontag(st):
    """New branch fx/qq-ontag = X0 (only remote tag qq-only has it) + Y1."""
    g('checkout', '-q', '-B', 'fx/qq-ontag', st['X0'])
    write('y1.txt', 'y1\n')
    sha = commit('qq on tag Y1')
    lci_both('ontag', 'fx/qq-ontag')
    push('fx/qq-ontag')
    record(st, 'ontag', 'fx/qq-ontag', sha)


def shape_taglight(st):
    """Lightweight tag qq-light on the head of fx/qq-one (control for qq-ann)."""
    tag_run(st, 'taglight', 'qq-light', st['shapes']['one']['sha'])


def shape_chainl(st):
    """Lightweight tag qq-chl on W2 = B0 + W1 + W2, commits that no branch or tag has."""
    g('checkout', '-q', '--detach', st['B0'])
    for i in (1, 2):
        write('w%d.txt' % i, 'w\n')
        w = commit('qq chain-light W%d' % i)
    tag_run(st, 'chainl', 'qq-chl', w)


def shape_ff(st):
    """fx/qq-ff pushed at B0, then fast-forwarded to the head of fx/qq-one (a commit the remote has)."""
    g('checkout', '-q', '-B', 'fx/qq-ff', st['B0'])
    push('fx/qq-ff')
    g('reset', '-q', '--hard', st['shapes']['one']['sha'])
    lci_both('ff', 'fx/qq-ff')
    push('fx/qq-ff')
    record(st, 'ff', 'fx/qq-ff', st['shapes']['one']['sha'])


def shape_tagb0(st):
    """Lightweight tag qq-b0 on B0: head of fx/qq-alias, fx/qq-base, fx/qq-k2 (k2 newest)."""
    tag_run(st, 'tagb0', 'qq-b0', st['B0'])


def shape_emptyhead(st):
    """One commit with an empty message on fx/qq-msg (head_commit.message empty)."""
    g('checkout', '-q', '-B', 'fx/qq-msg', st['shapes']['msg']['sha'])
    write('e1.txt', 'e1\n')
    sha = commit('', extra=('--allow-empty-message',))
    lci_both('emptyhead', 'fx/qq-msg')
    push('fx/qq-msg')
    record(st, 'emptyhead', 'fx/qq-msg', sha)


def shape_kmid(st):
    """New branch fx/qq-kmid at T1: inside fx/qq-three, not its head (no new commit)."""
    g('checkout', '-q', '-B', 'fx/qq-kmid', st['T1'])
    lci_both('kmid', 'fx/qq-kmid')
    push('fx/qq-kmid')
    record(st, 'kmid', 'fx/qq-kmid', st['T1'])


def shape_ktwo(st):
    """New branch fx/qq-k2 at B0, the head of fx/qq-alias and fx/qq-base (no new commit)."""
    g('checkout', '-q', '-B', 'fx/qq-k2', st['B0'])
    lci_both('ktwo', 'fx/qq-k2')
    push('fx/qq-k2')
    record(st, 'ktwo', 'fx/qq-k2', st['B0'])


SHAPES = {f.__name__[6:]: f for f in [shape_root, shape_known, shape_one, shape_three, shape_force, shape_rewind,
                                      shape_new, shape_merge, shape_msg, shape_tagnew, shape_tagann, shape_tagmid,
                                      shape_tagtwo, shape_tagchain, shape_ontag, shape_kmid, shape_ktwo,
                                      shape_taglight, shape_chainl, shape_ff, shape_tagb0, shape_emptyhead]}


# ---------------------------------------------------------------- GitHub
def gh_json(*a):
    return json.loads(subprocess.run(['gh'] + list(a), capture_output=True, text=True, encoding='utf-8',
                                     check=True).stdout)


def gh_collect(shape, info, timeout=1800):
    od = os.path.join(OUT, 'qq-' + shape)
    t0 = time.time()
    while True:
        runs = gh_json('api', f'repos/{REPO}/actions/runs?head_sha={info["sha"]}&event=push&per_page=50')
        rs = [r for r in runs['workflow_runs'] if r['head_branch'] == info['ref'] and r['name'] == 'qq-payload']
        if rs and all(r['status'] == 'completed' for r in rs):
            break
        if time.time() - t0 > timeout:
            print(shape, 'timeout', [r['status'] for r in rs], flush=True)
            return
        time.sleep(20)
    r = rs[0]
    jobs = gh_json('api', f'repos/{REPO}/actions/runs/{r["id"]}/jobs')['jobs']
    res = {'run_id': r['id'], 'url': r['html_url'], 'conclusion': r['conclusion'], 'n_runs': len(rs),
           'legs': {}, 'markers': {}}
    for j in jobs:
        log = subprocess.run(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'],
                             capture_output=True,
                             text=True, encoding='utf-8', errors='replace').stdout
        marks = {}
        for line in log.splitlines():
            line = line.strip('\r\ufeff')
            line = re.sub(r'^\d{4}-\d\d-\d\dT[\d:.]+Z ', '', line)
            m = MARK.match(line)
            if m:
                marks[m.group(1)] = m.group(2)
        res['legs'][j['name']] = {'conclusion': j['conclusion'], 'markers': marks}
        for k, v in marks.items():
            res['markers'].setdefault(k, v)
    json.dump(res, open(os.path.join(od, 'gh.json'), 'w', encoding='utf-8'), indent=1)
    print(shape, 'gh', r['id'], r['conclusion'], len(res['markers']), 'markers', flush=True)


def cmp(shape):
    od = os.path.join(OUT, 'qq-' + shape)
    try:
        gh = json.load(open(os.path.join(od, 'gh.json'), encoding='utf-8'))
    except FileNotFoundError:
        print('==', shape, 'no gh.json')
        return
    print('==', shape, gh['url'], gh['conclusion'], len(gh['markers']), 'markers')
    if not gh['markers']:
        return
    for leg, lg in gh['legs'].items():
        if lg['markers'] != gh['markers']:
            print('  gh legs differ:', leg)
    sides = {}
    for side in ('windows', 'linux'):
        try:
            loc = json.load(open(os.path.join(od, side + '.json'), encoding='utf-8'))
        except FileNotFoundError:
            print('  ', side, 'missing')
            continue
        if loc.get('error') or loc.get('warnings'):
            print('  ', side, 'error/warnings:', loc.get('error'), loc.get('warnings'))
        sides[side] = loc['markers']
    keys = sorted(set(gh['markers']).union(*[set(m) for m in sides.values()]))
    for k in keys:
        a = gh['markers'].get(k, '<none>')
        vals = {s: m.get(k, '<none>') for s, m in sides.items()}
        if any(v != a for v in vals.values()):
            same = len(set(vals.values())) == 1
            print('  %s gh=%s' % (k, a[:400]))
            for s, v in vals.items():
                if v != a:
                    print('  %s %s=%s' % (' ' * len(k), 'both' if same else s, v[:400]))
                    if same:
                        break


def cleanup():
    st = load()
    out = subprocess.run(['git', 'ls-remote', URL, 'refs/heads/fx/qq-*', 'refs/tags/qq-*'], capture_output=True,
                         text=True, env=GENV).stdout
    refs = [l.split('\t')[1] for l in out.splitlines() if '\t' in l]
    tags = [r for r in refs if r.startswith('refs/tags/') and not r.endswith('^{}')]
    if tags and os.path.isdir(R):
        g('push', '-q', 'origin', *[':' + t for t in tags])
    print('deleted tags', len(tags), 'branches kept', len(refs) - len(tags))


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    st = load()
    if cmd == 'run':
        for n in names:
            print('== run', n, flush=True)
            SHAPES[n](st)
            st = load() if os.path.exists(STATE) else st
    elif cmd == 'gh':
        for n in names:
            gh_collect(n, st['shapes'][n])
    elif cmd == 'cmp':
        for n in names:
            cmp(n)
    elif cmd == 'cleanup':
        cleanup()


if __name__ == '__main__':
    main()
