"""Apply migrations/*.sql in order, once each."""
import os, pathlib, sys
from orders.db import connect

def main():
    con = connect(); cur = con.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
    cur.execute("SELECT name FROM schema_migrations"); done = {r[0] for r in cur.fetchall()}
    n = 0
    for f in sorted(pathlib.Path(os.environ.get("MIGRATIONS", "migrations")).glob("*.sql")):
        if f.name in done:
            continue
        for stmt in f.read_text().split(";"):
            if stmt.strip():
                cur.execute(stmt)
        cur.execute("INSERT INTO schema_migrations VALUES (%s)", (f.name,)); n += 1
    con.commit(); print(f"DIFF::migrated.{sys.argv[1] if len(sys.argv) > 1 else 'x'}={n}")

if __name__ == "__main__":
    main()
