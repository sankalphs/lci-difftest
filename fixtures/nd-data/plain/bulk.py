import sqlite3, sys

db = sqlite3.connect(sys.argv[1])
rows = [(i, "s%d" % i) for i in range(20000)]
db.execute("create table big(id, sku)")
db.execute("insert into big values " + ",".join(["(?,?)"] * len(rows)), [x for r in rows for x in r])
print("DIFF::big=%d" % db.execute("select count(*) from big").fetchone())
