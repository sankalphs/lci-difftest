import json, os, sys, http.server, signal
name, port = sys.argv[1], int(sys.argv[2])
n = 0
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global n
        n += 1
        body = json.dumps({"name": name, "n": n, "path": self.path}).encode()
        self.send_response(200 if self.path != "/missing" else 404); self.end_headers(); self.wfile.write(body)
        print(f"{name} {self.path}", flush=True)
    def log_message(self, *a): pass
def bye(*a):
    print(f"{name} bye", flush=True); sys.exit(0)
signal.signal(signal.SIGINT, bye)
print(f"{name} listening", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
