#!/usr/bin/env python3
"""Run lci (or another command) with a fault proxy or with no network, in private folders.

Usage: le_run.py [options] -- <command> [args...]
  --state DIR     private folder: home, tool cache, tmp (default: LE_STATE)
  --rules JSON    rules of le_proxy.py (default: [], all passes)
  --none          no network at all (unshare -rn), --lo: the same with loopback up
  --down          the proxy address refuses each connection
  --limit S       stop the command after S seconds (default 90)
  --ca DIR        test CA (ca.crt, ca.key, bundle.crt); only this command trusts it
  --noproxy       remove NO_PROXY
  --cwd DIR       work directory
  --env K=V       more variables
Prints the command output, then one line "LE exit=<n> seconds=<t> connections=<n>", and the proxy log with --log.
"""
import argparse, json, os, re, signal, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_(AUTHOR|COMMITTER|EDITOR)', re.I)
PROXY = re.compile(r'^((https?|all)_proxy|(YARN|DOCKER|GLOBAL_AGENT|npm_config)_https?_proxy)$', re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', default=os.environ.get('LE_STATE'))
    ap.add_argument('--rules', default='[]')
    ap.add_argument('--limit', type=float, default=90)
    ap.add_argument('--ca')
    ap.add_argument('--cwd')
    ap.add_argument('--env', action='append', default=[])
    for f in ('none', 'lo', 'down', 'noproxy', 'log'):
        ap.add_argument('--' + f, action='store_true')
    a, cmd = ap.parse_known_args()
    cmd = cmd[1:] if cmd[:1] == ['--'] else cmd
    st = os.path.abspath(a.state)
    home, tmp = os.path.join(st, 'home'), os.path.join(st, 'tmp')
    os.makedirs(home, exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
    env.setdefault('RUSTUP_HOME', os.path.expanduser('~/.rustup'))
    env.update(HOME=home, TMPDIR=tmp, LCI_TOOL_CACHE=os.path.join(st, 'tools'), XDG_CACHE_HOME=os.path.join(st, 'cache'))
    env['JAVA_TOOL_OPTIONS'] = env.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + home
    with open(os.path.join(home, '.gitconfig'), 'w') as f:
        f.write('[user]\n\tname = difftest\n\temail = difftest@example.invalid\n')
    if a.ca:
        for k in ('SSL_CERT_FILE', 'GIT_SSL_CAINFO', 'CURL_CA_BUNDLE', 'NODE_EXTRA_CA_CERTS'):
            env[k] = os.path.join(os.path.abspath(a.ca), 'bundle.crt')
    if a.noproxy:
        for k in [k for k in env if 'no_proxy' in k.lower() or 'noproxy' in k.lower()]:
            del env[k]
    proxy, port, d = None, 9, tempfile.mkdtemp(dir=tmp, prefix='le-proxy-')
    rules, portf, logf = (os.path.join(d, x) for x in ('rules.json', 'port', 'log'))
    open(rules, 'w').write(json.dumps(json.loads(a.rules)))
    open(logf, 'w').close()
    if not (a.none or a.lo or a.down):
        proxy = subprocess.Popen([sys.executable, os.path.join(HERE, 'le_proxy.py'), rules, portf, logf, os.environ.get('HTTPS_PROXY', '')],
                                 env=dict(os.environ, LE_CA=os.path.abspath(a.ca) if a.ca else ''))
        while not os.path.exists(portf):
            time.sleep(0.02)
        port = int(open(portf).read())
    for k in list(env):
        if PROXY.match(k):
            env[k] = 'http://127.0.0.1:%d' % port
    env['JAVA_TOOL_OPTIONS'] = re.sub(r'proxyPort=\d+', 'proxyPort=%d' % port, env['JAVA_TOOL_OPTIONS'])
    if a.none or a.lo:
        for k in [k for k in env if PROXY.match(k)]:
            del env[k]
        up = 'import fcntl,os,socket,struct,sys\nif sys.argv[1]=="1": fcntl.ioctl(socket.socket(), 0x8914, struct.pack("16sh14x", b"lo", 0x41))\nos.execvp(sys.argv[2], sys.argv[2:])'
        cmd = ['unshare', '-rn', sys.executable, '-c', up, '1' if a.lo else '0'] + cmd
    for kv in a.env:
        k, _, v = kv.partition('=')
        env[k] = v.replace('{port}', str(port))
    t0 = time.time()
    p = subprocess.Popen(cmd, env=env, cwd=a.cwd, start_new_session=True)
    try:
        code = p.wait(a.limit)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGINT)
        try:
            p.wait(15)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
        code = 'stopped at the limit'
    dt = time.time() - t0
    if proxy:
        proxy.terminate()
        proxy.wait()
    lines = open(logf).read()
    sys.stdout.flush()
    print('LE exit=%s seconds=%.1f connections=%d' % (code, dt, lines.count('CONNECT ')), flush=True)
    if a.log:
        print(lines)


if __name__ == '__main__':
    main()
