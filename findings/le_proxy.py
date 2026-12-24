#!/usr/bin/env python3
"""A small forwarding proxy with faults, for tests of a bad network.

Usage: le_proxy.py <rules.json> <port file> <log file> [upstream proxy URL]

It listens on 127.0.0.1 (a free port, or LE_PORT), takes CONNECT, and passes it on to the upstream proxy (default: HTTPS_PROXY
of the caller; none: a direct connection). rules.json is read again for each connection:

  [{"host": "nodejs.org", "fault": "silent"}, ...]     the first rule whose host pattern fits wins

Faults:
  pass             forward (default)
  refuse           close the connection at once
  status:N         answer CONNECT with HTTP N (403, 407, 502, 503)
  silent           accept CONNECT, then never answer
  silent-connect   take CONNECT and never answer it
  cut:N            forward, cut after N bytes from the server
  stall:N          forward, stop after N bytes from the server and keep the connection open
  slow:N           forward N bytes per second from the server
  delay:S          forward after S seconds
  page:FILE        end TLS here with a certificate of the test CA (LE_CA=dir with ca.crt and ca.key) and answer each request
                   with the raw HTTP answer in FILE (a login or block page of a company network)
"first": n         the fault holds for the first n connections of the rule only
"""
import datetime, fnmatch, json, os, socket, ssl, subprocess, sys, threading, time
from urllib.parse import urlparse

RULES, PORTF, LOGF = sys.argv[1:4]
UP = urlparse(sys.argv[4] if len(sys.argv) > 4 else os.environ.get('HTTPS_PROXY', ''))
CA = os.environ.get('LE_CA', '')
lock = threading.Lock()
count = {}


def log(*a):
    with lock, open(LOGF, 'a') as f:
        print(datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3], *a, file=f)


def rule(host):
    for i, r in enumerate(json.load(open(RULES))):
        if fnmatch.fnmatch(host, r['host']):
            with lock:
                k = json.dumps(r)
                count[k] = count.get(k, 0) + 1
                if r.get('first') and count[k] > r['first']:
                    return 'pass'
            return r['fault']
    return 'pass'


def head(s):
    b = b''
    while b'\r\n\r\n' not in b:
        d = s.recv(1)
        if not d:
            break
        b += d
    return b


def cert(host):
    p = os.path.join(CA, host)
    with lock:
        if not os.path.exists(p + '.crt'):
            run = lambda *a, **k: subprocess.run(a, check=True, capture_output=True, **k)
            run('openssl', 'req', '-newkey', 'rsa:2048', '-nodes', '-keyout', p + '.key', '-out', p + '.csr', '-subj', '/CN=' + host[:60])
            with open(p + '.ext', 'w') as f:
                f.write('subjectAltName=DNS:%s\nextendedKeyUsage=serverAuth\n' % host)
            run('openssl', 'x509', '-req', '-in', p + '.csr', '-CA', CA + '/ca.crt', '-CAkey', CA + '/ca.key', '-CAcreateserial',
                '-days', '3', '-extfile', p + '.ext', '-out', p + '.crt')
    return p + '.crt', p + '.key'


def pump(a, b, cut=None, bps=None, tag='', stall=None, gone=None):
    n = 0
    try:
        while True:
            d = a.recv(min(bps, 65536) if bps else 65536)
            if not d:
                break
            if cut is not None and n + len(d) >= cut:
                b.sendall(d[:cut - n])
                log(tag, 'stalls after' if stall else 'cut after', cut)
                if stall:  # until the client goes away
                    stall.wait()
                break
            n += len(d)
            b.sendall(d)
            if bps:
                time.sleep(len(d) / bps)
    except OSError:
        pass
    if gone:
        gone.set()
    for s in (a, b):
        try:
            s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def serve(c):
    try:
        h = head(c)
        if not h:
            return
        line = h.split(b'\r\n')[0].decode('latin1')
        method, target = line.split()[:2]
        host = target.rsplit(':', 1)[0] if method == 'CONNECT' else (urlparse(target).hostname or '')
        f = rule(host)
        log(line, '->', f)
        kind, _, arg = f.partition(':')
        if kind == 'refuse':
            return
        if kind == 'silent-connect':
            c.recv(1)
            return
        if kind == 'status':
            c.sendall(('HTTP/1.1 %s Injected\r\nContent-Length: 0\r\nConnection: close\r\n\r\n' % arg).encode())
            return
        if method != 'CONNECT':
            c.sendall(b'HTTP/1.1 502 Plain HTTP is not forwarded\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
            return
        if kind == 'silent':
            c.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
            while c.recv(65536):
                pass
            return
        if kind == 'page':
            c.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(*cert(host))
            with ctx.wrap_socket(c, server_side=True) as t:
                log(host, head(t).split(b'\r\n')[0].decode('latin1'), '-> page')
                t.sendall(open(arg, 'rb').read())
            return
        if kind == 'delay':
            time.sleep(float(arg))
        if UP.hostname:
            u = socket.create_connection((UP.hostname, UP.port), 30)
            u.sendall(h)
            r = head(u)
            c.sendall(r)
            if b' 200' not in r.split(b'\r\n')[0]:
                log(host, 'upstream says', r.split(b'\r\n')[0].decode('latin1'))
                return
        else:
            u = socket.create_connection((host, int(target.rsplit(':', 1)[1])), 30)
            c.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
        u.settimeout(None)
        gone = threading.Event()
        threading.Thread(target=pump, args=(c, u), kwargs={'gone': gone}, daemon=True).start()
        pump(u, c, int(arg) if kind in ('cut', 'stall') else None, int(arg) if kind == 'slow' else None, host, gone if kind == 'stall' else None)
    except Exception as e:
        log('error', repr(e))
    finally:
        try:
            c.close()
        except OSError:
            pass


def main():
    s = socket.create_server(('127.0.0.1', int(os.environ.get('LE_PORT', '0'))), backlog=128)
    with open(PORTF + '.tmp', 'w') as f:
        f.write(str(s.getsockname()[1]))
    os.rename(PORTF + '.tmp', PORTF)
    while True:
        c, _ = s.accept()
        threading.Thread(target=serve, args=(c,), daemon=True).start()


if __name__ == '__main__':
    main()
