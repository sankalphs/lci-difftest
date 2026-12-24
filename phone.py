"""A stand-in for a phone with wireless debugging, for machines without one: speaks the adb protocol.
usage: phone.py <port> <folder>   (each file in the folder is an installed app with its data)"""
import os, socket, struct, sys, threading
port, apps = int(sys.argv[1]), sys.argv[2]


def pack(cmd, a, b, d=b''):
    c = struct.unpack('<I', cmd)[0]
    return struct.pack('<6I', c, a, b, len(d), sum(d), c ^ 0xffffffff) + d


def full(s, n):
    b = b''
    while len(b) < n:
        x = s.recv(n - len(b))
        if not x:
            raise EOFError
        b += x
    return b


def shell(cmd):
    w = cmd.replace("'", '').split()
    if w[:2] == ['pm', 'uninstall']:
        os.remove(os.path.join(apps, os.path.basename(w[-1])))
        return 'Success\n'
    if w[:2] == ['pm', 'list']:
        return ''.join('package:%s\n' % a for a in sorted(os.listdir(apps)))
    return ''


def serve(s):
    n = 1
    try:
        while True:
            cmd, a, _, ln, _, _ = struct.unpack('<4s5I', full(s, 24))
            d = full(s, ln)
            if cmd == b'CNXN':
                s.sendall(pack(b'CNXN', 0x01000000, 4096, b'device::ro.product.model=Phone_of_user;features=\0'))
            elif cmd == b'OPEN':
                n += 1
                svc = d.rstrip(b'\0').decode()
                s.sendall(pack(b'OKAY', n, a))
                out = shell(svc[6:]).encode() if svc.startswith('shell:') else b''
                if out:
                    s.sendall(pack(b'WRTE', n, a, out))
                    full(s, 24)
                s.sendall(pack(b'CLSE', n, a))
    except (EOFError, OSError):
        pass


srv = socket.create_server(('127.0.0.1', port))
while True:
    threading.Thread(target=serve, args=(srv.accept()[0],), daemon=True).start()
