import os
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(os.environ.get("API_MODE", "none").encode())


HTTPServer(("127.0.0.1", 8123), H).serve_forever()
