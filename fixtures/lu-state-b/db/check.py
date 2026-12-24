import sqlite3
print(sqlite3.connect("shop.sqlite3").execute("select email from users").fetchall())
