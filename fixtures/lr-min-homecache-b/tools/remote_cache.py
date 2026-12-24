"""A stand-in for the Turborepo remote cache. fake_remote.py <port> <dir>"""
import http.server, os, sys, json
D = sys.argv[2]; os.makedirs(D, exist_ok=True)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def r(self, c, b=b'', t='application/json', h={}):
        self.send_response(c); self.send_header('Content-Type', t); self.send_header('Content-Length', str(len(b)))
        for k, v in h.items(): self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(b)
    def log(self): print(self.command, self.path.split('?')[0], 'auth' if self.headers.get('Authorization') else 'noauth', flush=True)
    def do_GET(self):
        self.log(); p = self.path.split('?')[0]
        if '/artifacts/status' in p: return self.r(200, b'{"status":"enabled"}')
        if '/artifacts/' in p:
            f = os.path.join(D, p.rsplit('/', 1)[1])
            if os.path.exists(f): return self.r(200, open(f, 'rb').read(), 'application/octet-stream', {'x-artifact-duration': '1'})
            return self.r(404)
        self.r(200, json.dumps({'user': {'id': 'u', 'username': 'u', 'email': 'u@example.invalid', 'name': 'u'}, 'teams': [], 'pagination': {'count': 0}}).encode())
    do_HEAD = do_GET
    def do_PUT(self):
        self.log(); b = self.rfile.read(int(self.headers.get('Content-Length', 0))) if self.headers.get('Content-Length') else b''
        if 'chunked' in (self.headers.get('Transfer-Encoding') or ''):
            while True:
                n = int(self.rfile.readline().split(b';')[0], 16); b += self.rfile.read(n); self.rfile.readline()
                if n == 0: break
        open(os.path.join(D, self.path.split('?')[0].rsplit('/', 1)[1]), 'wb').write(b); self.r(202, b'{"urls":[]}')
    def do_POST(self):
        self.log(); self.rfile.read(int(self.headers.get('Content-Length', 0))); self.r(200, b'{}')
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
