import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(s):
        b = json.dumps({"v": sys.argv[1], "path": s.path, "proto": s.headers.get("X-Forwarded-Proto"), "host": s.headers.get("Host")}).encode()
        s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), H).serve_forever()
