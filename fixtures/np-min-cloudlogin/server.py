# stands for a cloud API or a package registry: refuses a request without a login, and writes down each request that has one
import http.server, sys
port, log, needs_login = int(sys.argv[1]), sys.argv[2], len(sys.argv) < 4
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def do(self):
        self.rfile.read(int(self.headers.get('content-length') or 0))
        ok = bool(self.headers.get('authorization')) or not needs_login
        if ok:
            with open(log, 'a') as f: f.write(self.command + ' ' + self.path.split('?')[0] + '\n')
        b = b'' if self.command == 'PUT' else b'{}'
        self.send_response(200 if ok else 401); self.send_header('content-type', 'application/json'); self.send_header('etag', '"0"'); self.send_header('content-length', str(len(b))); self.end_headers()
        if self.command != 'HEAD': self.wfile.write(b)
    do_GET = do_PUT = do_POST = do_DELETE = do_HEAD = do_PATCH = do
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
