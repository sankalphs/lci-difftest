import os, sqlalchemy as sa
from concurrent.futures import ThreadPoolExecutor

def test_count(db):
    assert db.execute(sa.text("select count(*) from users")).scalar() == 4

def test_order(db):
    names = [r[0] for r in db.execute(sa.text("select name from users order by name"))]
    print("order", names)
    assert names == ["a", "B", "c", "Ä"]          # planted: depends on the collation

def test_email_not_null(db):
    assert db.execute(sa.text("select count(*) from users where email is null")).scalar() == 0  # planted: no backfill

def test_advisory(db):
    assert db.execute(sa.text("select pg_try_advisory_lock(42)")).scalar() is True

def test_many_connections():
    e = sa.create_engine(os.environ["DB_URL"], pool_size=90)
    cs = [e.connect() for _ in range(90)]
    assert len(cs) == 90
    [c.close() for c in cs]
