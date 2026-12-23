from .db import connect

def create(email, cents):
    con = connect(); cur = con.cursor()
    cur.execute("INSERT INTO customers(email) VALUES (%s) ON CONFLICT (email) DO UPDATE SET email = excluded.email RETURNING id", (email,))
    cid = cur.fetchone()[0]
    cur.execute("INSERT INTO orders(customer_id, total_cents) VALUES (%s, %s) RETURNING id", (cid, cents))
    oid = cur.fetchone()[0]; con.commit(); return oid

def get(oid):
    cur = connect().cursor(); cur.execute("SELECT id, total_cents, status FROM orders WHERE id = %s", (oid,)); r = cur.fetchone()
    return r and {"id": r[0], "total": r[1] / 100, "status": r[2]}

def by_status(status):
    cur = connect().cursor()
    cur.execute("SELECT id FROM orders WHERE status = %s ORDER BY id DESC", (status,)); return [r[0] for r in cur.fetchall()]
