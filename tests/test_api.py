import json, threading, unittest, urllib.request, urllib.error
from orders import api

class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = api.serve(); threading.Thread(target=cls.s.serve_forever, daemon=True).start(); cls.u = f"http://127.0.0.1:{cls.s.server_port}"
    def post(self, d):
        r = urllib.request.Request(self.u + "/orders", json.dumps(d).encode(), method="POST")
        try:
            with urllib.request.urlopen(r) as x: return x.status
        except urllib.error.HTTPError as e: return e.code
        except Exception as e: return type(e).__name__
    def test_health(self):
        self.assertEqual(json.load(urllib.request.urlopen(self.u + "/health")), {"ok": True})
    def test_create(self): self.assertEqual(self.post({"email": "z@example.invalid", "total_cents": 5}), 201)
    def test_zero(self):  # planted: the CHECK constraint is not mapped to 400
        self.assertEqual(self.post({"email": "z@example.invalid", "total_cents": 0}), 400)
