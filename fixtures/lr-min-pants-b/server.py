import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"total=6")
http.server.HTTPServer(("127.0.0.1", 18733), H).serve_forever()
