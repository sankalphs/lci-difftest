import http.server
import socketserver
import sys


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"DIFF::server=ok\n")

    def address_string(self):
        return "unix"


socketserver.UnixStreamServer(sys.argv[1], Handler).serve_forever()
