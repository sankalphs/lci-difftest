import socketserver

class Hello(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(b"hello\n")          # then the server closes the connection

with socketserver.TCPServer(("127.0.0.1", 9471), Hello) as s:      # Python does not set SO_REUSEADDR here
    s.serve_forever()
