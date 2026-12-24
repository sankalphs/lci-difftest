# A small line server, as many test suites start one.
import socketserver, sys

class Echo(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(b"echo " + self.rfile.readline())      # then the server closes the connection

if __name__ == "__main__":
    with socketserver.TCPServer(("127.0.0.1", 9471), Echo) as s:
        print("listening", flush=True)
        s.serve_forever()
