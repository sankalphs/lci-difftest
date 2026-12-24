"""A very small Wayland compositor for tests: it draws nothing and logs which window a client opens. usage: wl.py <socket> <log>"""
import os, socket, struct, sys, threading
SOCK, LOG = sys.argv[1:3]
G = [('wl_compositor', 4), ('wl_subcompositor', 1), ('wl_shm', 1), ('xdg_wm_base', 1), ('wl_seat', 1), ('wl_output', 2), ('wl_data_device_manager', 3)]
NEW = {('wl_compositor', 0): 'wl_surface', ('wl_compositor', 1): 'wl_region', ('wl_shm', 0): 'wl_shm_pool', ('wl_shm_pool', 0): 'wl_buffer',
       ('wl_subcompositor', 1): 'wl_subsurface', ('xdg_wm_base', 1): 'xdg_positioner', ('xdg_wm_base', 2): 'xdg_surface', ('xdg_surface', 1): 'xdg_toplevel',
       ('xdg_surface', 2): 'xdg_popup', ('wl_seat', 0): 'wl_pointer', ('wl_seat', 1): 'wl_keyboard', ('wl_seat', 2): 'wl_touch',
       ('wl_data_device_manager', 0): 'wl_data_source', ('wl_data_device_manager', 1): 'wl_data_device'}
def log(s): open(LOG, 'a').write(s + '\n')
def st(s): b = s.encode() + b'\0'; return struct.pack('I', len(b)) + b + b'\0' * (-len(b) % 4)
def rs(b, o): n, = struct.unpack_from('I', b, o); return b[o + 4:o + 3 + n].decode(), o + 4 + (n + 3 & ~3)
def client(c):
    pid = struct.unpack('3i', c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[0]
    try: exe = os.path.basename(os.readlink(f'/proc/{pid}/exe'))
    except OSError: exe = '?'
    ob = {1: 'wl_display'}; xs = {}; top = {}; att = {}; cbs = {}; done = set(); ser = [1]; buf = b''
    def ev(o, op, d=b''): c.sendall(struct.pack('II', o, (8 + len(d)) << 16 | op) + d)
    try:
        while True:
            d, fds, _, _ = socket.recv_fds(c, 65536, 28)
            for f in fds: os.close(f)
            if not d: return
            buf += d
            while len(buf) >= 8:
                o, x = struct.unpack_from('II', buf); n, op = x >> 16, x & 65535
                if len(buf) < n: break
                a, buf = buf[8:n], buf[n:]; i = ob.get(o); u = lambda k=0: struct.unpack_from('I', a, 4 * k)[0]
                if (i, op) in NEW: ob[u()] = NEW[i, op]
                if i == 'wl_display' and op == 0: ser[0] += 1; ev(u(), 0, struct.pack('I', ser[0])); ev(1, 1, struct.pack('I', u()))
                elif i == 'wl_display' and op == 1:
                    ob[u()] = 'wl_registry'
                    for k, (g, v) in enumerate(G): ev(u(), 0, struct.pack('I', k + 1) + st(g) + struct.pack('I', v))
                elif i == 'wl_registry':
                    g, p = rs(a, 4); _, w = struct.unpack_from('II', a, p); ob[w] = g
                    if g == 'wl_shm': ev(w, 0, struct.pack('I', 0)); ev(w, 0, struct.pack('I', 1))
                    if g == 'wl_seat': ev(w, 0, struct.pack('I', 0))
                    if g == 'wl_output':
                        ev(w, 0, struct.pack('5i', 0, 0, 300, 200, 0) + st('lj') + st('lj') + struct.pack('i', 0))
                        ev(w, 1, struct.pack('I3i', 3, 1280, 1024, 60000)); ev(w, 3, struct.pack('i', 1)); ev(w, 2)
                elif i == 'xdg_wm_base' and op == 2: xs[u(1)] = u()
                elif i == 'xdg_surface' and op == 1: top[o] = u()
                elif i == 'xdg_toplevel' and op == 2: log(f'wayland: {exe} opened a window "{rs(a, 0)[0]}"')
                elif i == 'wl_surface' and op == 1: att[o] = u()
                elif i == 'wl_surface' and op == 3: cbs.setdefault(o, []).append(u())
                elif i == 'wl_surface' and op == 6:
                    ser[0] += 1
                    if o in xs and xs[o] not in done:
                        done.add(xs[o])
                        if xs[o] in top: ev(top[xs[o]], 0, struct.pack('iiI', 0, 0, 0))
                        ev(xs[o], 0, struct.pack('I', ser[0]))
                    if att.get(o): ev(att.pop(o), 0)
                    for k in cbs.pop(o, []): ev(k, 0, struct.pack('I', ser[0])); ev(1, 1, struct.pack('I', k))
    except OSError: pass
    finally: c.close()
if os.path.exists(SOCK): os.remove(SOCK)
s = socket.socket(socket.AF_UNIX); s.bind(SOCK); s.listen(16)
while True: threading.Thread(target=client, args=(s.accept()[0],), daemon=True).start()
