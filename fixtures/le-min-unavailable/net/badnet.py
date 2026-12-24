#!/usr/bin/env python3
"""Run a command behind a proxy that spoils one host: badnet.py <fault> <host> <command> [args...]

Faults: status:N  the proxy answers CONNECT with HTTP N (a company proxy that is down or refuses)
        stall:N   the server goes silent after N bytes (train, bad Wi-Fi)
        page      a login page with status 200 for each request (hotel or company network that opens TLS);
                  only the command trusts the test CA
All other hosts pass, through HTTPS_PROXY when it is set. Needs openssl for page.
"""
import os, socket, ssl, subprocess, sys, tempfile, threading
from urllib.parse import urlparse

fault, bad, cmd = sys.argv[1], sys.argv[2], sys.argv[3:]
up = urlparse(os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy') or '')
page = b'<!DOCTYPE html>\n<html><head><title>Sign in</title></head><body>Please sign in to use the internet.</body></html>\n'
tmp = tempfile.TemporaryDirectory()
d = tmp.name


def head(s):
    b = b''
    while not b.endswith(b'\r\n\r\n'):
        x = s.recv(1)
        if not x:
            break
        b += x
    return b


def pump(a, b, stop=None, gone=None):
    n = 0
    try:
        while True:
            x = a.recv(65536)
            if not x:
                break
            n += len(x)
            if stop is not None and n > stop:
                gone.wait()  # silent, the connection stays open
                break
            b.sendall(x)
    except OSError:
        pass
    if stop is None:
        gone.set()
    for s in (a, b):
        try:
            s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def serve(c):
    with c:
        h = head(c)
        if not h.startswith(b'CONNECT '):
            c.sendall(b'HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
            return
        host, port = h.split()[1].decode().rsplit(':', 1)
        kind, _, arg = fault.partition(':') if host == bad else ('', '', '')
        if kind == 'status':
            c.sendall(b'HTTP/1.1 %s Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n' % arg.encode())
            return
        if kind == 'page':
            c.sendall(b'HTTP/1.1 200 OK\r\n\r\n')
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(d + '/host.crt', d + '/host.key')
            with ctx.wrap_socket(c, server_side=True) as t:
                head(t)
                t.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: %d\r\nConnection: close\r\n\r\n' % len(page) + page)
            return
        u = socket.create_connection((up.hostname, up.port) if up.hostname else (host, int(port)))
        if up.hostname:
            u.sendall(h)
            c.sendall(head(u))
        else:
            c.sendall(b'HTTP/1.1 200 OK\r\n\r\n')
        gone = threading.Event()
        threading.Thread(target=pump, args=(c, u, None, gone), daemon=True).start()
        pump(u, c, int(arg), gone) if kind == 'stall' else pump(u, c, None, gone)


def accept(s):
    while True:
        threading.Thread(target=serve, args=(s.accept()[0],), daemon=True).start()


def openssl(*a):
    subprocess.run(('openssl',) + a, check=True, capture_output=True)


env = dict(os.environ)
if fault == 'page':
    openssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', d + '/ca.key', '-out', d + '/ca.crt', '-days', '2',
            '-subj', '/CN=badnet test CA', '-addext', 'basicConstraints=critical,CA:TRUE')
    openssl('req', '-newkey', 'rsa:2048', '-nodes', '-keyout', d + '/host.key', '-out', d + '/host.csr', '-subj', '/CN=badnet')
    with open(d + '/ext', 'w') as f:
        f.write('subjectAltName=DNS:%s\n' % bad)
    openssl('x509', '-req', '-in', d + '/host.csr', '-CA', d + '/ca.crt', '-CAkey', d + '/ca.key', '-CAcreateserial', '-days', '2',
            '-extfile', d + '/ext', '-out', d + '/host.crt')
    with open(d + '/bundle.crt', 'wb') as f:
        for p in (env.get('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt', d + '/ca.crt'):
            f.write(open(p, 'rb').read())
    env['SSL_CERT_FILE'] = d + '/bundle.crt'
srv = socket.create_server(('127.0.0.1', 0))
threading.Thread(target=accept, args=(srv,), daemon=True).start()
env['HTTPS_PROXY'] = env['https_proxy'] = 'http://127.0.0.1:%d' % srv.getsockname()[1]
try:
    code = subprocess.run(cmd, env=env).returncode
except KeyboardInterrupt:
    code = 130
tmp.cleanup()
sys.exit(code)
