import pathlib, sqlite3, sys

db = sqlite3.connect(sys.argv[2])
v = db.execute("pragma user_version").fetchone()[0]
for f in sorted(pathlib.Path(__file__).parent.glob("*.sql")):
    n = int(f.name[:3])
    if n > v:
        db.executescript(f.read_text() + "\npragma user_version=%d;" % n)
        print("applied", f.name)
print("at", db.execute("pragma user_version").fetchone()[0])
