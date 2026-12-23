import app
with app.db() as c: c.execute("insert into o(item, qty) values('seed', 1)")
