"""A small HTTP remote cache for bazel (GET and PUT). cache_server.py <port> <dir>"""
import http.server, os, sys
D = sys.argv[2]; os.makedirs(D, exist_ok=True)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def p(self): return os.path.join(D, self.path.strip('/').replace('/', '_'))
    def do_GET(self):
        try: b = open(self.p(), 'rb').read(); c = 200
        except OSError: b = b''; c = 404
        self.send_response(c); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_PUT(self):
        n = int(self.headers.get('Content-Length', 0)); open(self.p(), 'wb').write(self.rfile.read(n))
        self.send_response(200); self.send_header('Content-Length', '0'); self.end_headers()
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
