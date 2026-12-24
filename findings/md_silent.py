#!/usr/bin/env python3
"""Time a command while the network accepts connections but never answers (md3, md4). Linux.

  md_silent.py proxy <seconds> <command...>    HTTP(S)_PROXY is a local server that never answers
  md_silent.py remote <seconds> <command...>   {URL} in the command is a git URL on that server
The command is stopped after <seconds>. Prints the exit code, the time and what the server was asked for."""
import os, socket, subprocess, sys, threading, time

mode, limit, cmd = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
srv = socket.socket()
srv.bind(('127.0.0.1', 0))
srv.listen(50)
url = 'http://127.0.0.1:%d' % srv.getsockname()[1]
asked, keep = [], []


def accept():
    while True:
        c, _ = srv.accept()
        keep.append(c)
        asked.append(c.recv(300).split(b'\r')[0].decode(errors='replace'))


threading.Thread(target=accept, daemon=True).start()
env = dict(os.environ)
if mode == 'proxy':
    for k in ('HTTPS_PROXY', 'HTTP_PROXY', 'https_proxy', 'http_proxy'):
        env[k] = url
cmd = [a.replace('{URL}', url + '/o/r.git') for a in cmd]
t = time.time()
p = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    rc = p.wait(limit)
except subprocess.TimeoutExpired:
    p.terminate()
    p.wait()
    rc = 'stopped'
print('exit=%s time=%.1fs asked=%s' % (rc, time.time() - t, asked))
