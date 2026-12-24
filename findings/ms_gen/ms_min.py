#!/usr/bin/env python3
"""ms_min.py <fixture> [mode,...] [extra lci args]: lci runs of a ms-min fixture with the state of a developer (DEV), both builds."""
import json, os, subprocess, sys, tempfile
import ms_run as R
L, DT = R.L, R.DT
OLD = os.environ['LCI_OLD']
CRED = "git config --global credential.helper '!f() { echo username=dev; echo password=dummy; }; f'\n"
DEV = {
 'ms-min-ignoredfile': 'echo 22 > .nvmrc; echo "{}" > config.local.json; npm install --package-lock-only --no-audit --no-fund > /dev/null',
 'ms-min-filemode': 'git config core.fileMode false; chmod +x build.sh .github/actions/hello/entrypoint.sh',
 'ms-min-otherbranch': 'git update-ref refs/remotes/origin/main HEAD',
 'ms-min-warnmissing': 'git update-ref refs/remotes/origin/main HEAD; git branch main; git tag v0.9.0',
 'ms-min-nopersist': CRED,
 'ms-min-ghtoken': 'mkdir -p ~/.config/gh && printf "github.com:\\n    user: dev\\n    oauth_token: dummy-not-a-token\\n    git_protocol: https\\n" > ~/.config/gh/hosts.yml',
 'ms-min-localimage': "printf 'FROM busybox:1.36\\nCMD [\"true\"]\\n' | docker build -q -t ms-app:dev - > /dev/null",
 'ms-min-localtag': 'git tag ms-v1.0.0',
}
ENV = {'ms-min-term': {'TERM': 'xterm-256color'}}


def go(fx, modes=('default', 'isolate', 'hosted'), extra=(), builds=('lci', OLD), dev=None, envx=None):
    for b in builds:
        for mode in modes:
            env = L.clean_env(); env['HOME'] = tempfile.mkdtemp(prefix='h', dir=DT + '/homes'); env['TMPDIR'] = tempfile.mkdtemp(prefix='t', dir=DT + '/t')
            for k in ('TMP', 'TEMP', 'GIT_CONFIG_COUNT', 'GIT_EDITOR', 'GIT_TERMINAL_PROMPT', 'TERM'): env.pop(k, None)
            env.update(ENV.get(fx, {})); env.update(envx or {})
            w = tempfile.mkdtemp(prefix='w', dir=DT + '/work') + '/lci-difftest'
            for a in (['config', '--global', 'user.name', 'dev'], ['config', '--global', 'user.email', 'dev@example.invalid'], ['clone', '-q', '--single-branch', '-b', 'fx/' + fx, R.URL, w]):
                subprocess.run(['git'] + a, check=True, env=env)
            p = subprocess.run(['bash', '-ec', dev if dev is not None else DEV.get(fx, 'true')], cwd=w, env=env, capture_output=True, text=True)
            if p.returncode: print('DEV', p.stderr[-400:])
            st = subprocess.run(['git', 'status', '--porcelain'], cwd=w, env=env, capture_output=True, text=True).stdout.strip()
            c = ['timeout', '-k', '5', '120', b, 'run', '--json', '--no-cache'] + {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}[mode] + list(extra)
            p = subprocess.run(c, cwd=w, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            try: d = json.loads(p.stdout)
            except Exception: print(fx, mode, 'RAW', p.stdout[-300:], p.stderr[-300:]); continue
            r = d.get('result') or {}
            print(f"{fx} {'main' if b == 'lci' else '5b2d0a9'} {mode}: exit {p.returncode} {(d.get('error') or {}).get('message', '')[:80]} status='{st[:60]}'")
            for j in r.get('jobs', []): print('    ', j['key'], j['status'], (j.get('reason') or '') + ' ' + (j.get('error') or '')[:160])
            for f in r.get('failures') or []: print('     FAIL', f['job'], f['step_name'], f['exit_code'], (f.get('error') or '')[:120], (f.get('tail') or [''])[-1][:150])
            for x in r.get('warnings') or []: print('     W', x[:260])
            print('     gaps', [g['id'] + ' ' + g['reason'] for g in r.get('gaps') or []], (r.get('parity') or {}).get('status'))


if __name__ == '__main__':
    go(sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else ('default', 'isolate', 'hosted'), sys.argv[3:])
