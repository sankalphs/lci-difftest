"""Orders API (WSGI)."""
import json, os, sqlite3, sys
DB = os.environ.get("DB", "orders.db")
def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.execute("create table if not exists o(id integer primary key, item text, qty int)"); return c
def app(env, start):
    path, m = env["PATH_INFO"], env["REQUEST_METHOD"]
    def out(code, body):
        b = json.dumps(body).encode(); start(code, [("Content-Type", "application/json"), ("Content-Length", str(len(b)))]); return [b]
    if path == "/healthz": return out("200 OK", {"ok": True, "rev": os.environ.get("REV", "none")})
    if path == "/orders" and m == "GET":
        with db() as c: return out("200 OK", [dict(r) for r in c.execute("select * from o order by id")])
    if path == "/orders" and m == "POST":
        o = json.loads(env["wsgi.input"].read(int(env["CONTENT_LENGTH"] or 0)))
        if o["qty"] < 0: return out("200 OK", {"error": "qty"})  # planted: must be 422
        with db() as c: c.execute("insert into o(item, qty) values(?,?)", (o["item"], o["qty"]))
        print("created", o["item"], file=sys.stderr, flush=True)
        return out("201 Created", o)
    return out("404 Not Found", {"error": "no route"})
