import os, sqlalchemy as sa
e = sa.create_engine(os.environ["DB_URL"])
with e.connect() as c:
    for k in ("server_version_num TimeZone max_connections shared_buffers lc_collate datcollate default_transaction_isolation server_encoding ssl data_directory listen_addresses log_timezone".split()):
        try: v = c.execute(sa.text("select datcollate from pg_database where datname=current_database()" if k == "datcollate" else "show " + k)).scalar()
        except Exception as x: v = "ERR"; c.rollback()
        print(f"DIFF::pg.{k}={v}")
    print("DIFF::pg.tables=%s" % c.execute(sa.text("select count(*) from information_schema.tables where table_schema='public'")).scalar())
    print("DIFF::pg.client_is_loopback=%s" % c.execute(sa.text("select host(inet_client_addr()) like '127%'")).scalar())
