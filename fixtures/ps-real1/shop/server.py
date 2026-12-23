import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from .cart import total


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        n = int(self.path.rsplit("/", 1)[-1] or 0)
        body = json.dumps({"total": total([1.0] * n, 0.1)}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
