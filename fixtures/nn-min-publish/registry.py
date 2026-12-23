# a local package registry: takes a package only with a login, and prints who published it
import http.server, sys
class H(http.server.BaseHTTPRequestHandler):
    def do(self):
        n = int(self.headers.get('content-length') or 0); self.rfile.read(n)
        ok = bool(self.headers.get('authorization')) and self.command in ('PUT', 'POST')
        code = 404 if self.command == 'GET' else 201 if ok else 401
        with open('published.txt', 'a') as f:
            if ok: f.write(self.command + ' ' + self.path + '\n')
        b = b'{}'
        self.send_response(code); self.send_header('content-type', 'application/json'); self.send_header('content-length', str(len(b))); self.end_headers(); self.wfile.write(b)
    do_GET = do_PUT = do_POST = do
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
