import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from . import repo

class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"ok": True})
        o = repo.get(int(self.path.rsplit("/", 1)[1]))
        self._send(200 if o else 404, o or {})
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["content-length"])))
        try:
            self._send(201, {"id": repo.create(d["email"], d["total_cents"])})
        except ValueError as e:
            self._send(400, {"error": str(e)})
    def log_message(self, *a): pass

def serve(port=0):
    return HTTPServer(("127.0.0.1", port), H)
