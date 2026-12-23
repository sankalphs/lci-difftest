import http.server, json, os, threading, unittest, urllib.request


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"path": self.path}).encode())

    def log_message(self, *a):
        pass


class T(unittest.TestCase):
    def test_get(self):
        s = http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ["API_PORT"])), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        with urllib.request.urlopen(f"http://127.0.0.1:{os.environ['API_PORT']}/x") as r:
            self.assertEqual(json.load(r)["path"], "/x")


if __name__ == "__main__":
    unittest.main(verbosity=2)
