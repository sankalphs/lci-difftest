import json, os, signal, socketserver, sys, threading, time

path, ttl = sys.argv[1], float(sys.argv[2])
tables = {}


class H(socketserver.StreamRequestHandler):
    def handle(self):
        q = json.loads(self.rfile.readline())
        if q["op"] == "put":
            tables[q["name"]] = q["cols"]
        self.wfile.write((json.dumps({"tables": tables, "env": {k: os.environ.get(k) for k in q.get("env", [])}}, sort_keys=True) + "\n").encode())


signal.signal(signal.SIGHUP, signal.SIG_IGN)
threading.Thread(target=lambda: (time.sleep(ttl), os._exit(0)), daemon=True).start()
socketserver.ThreadingUnixStreamServer(path, H).serve_forever()
