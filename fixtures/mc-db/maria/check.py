import os, pymysql, redis
c = pymysql.connect(host="localhost", port=int(os.environ["PORT"]), user="root", password="pw", database="app")
cur = c.cursor()
for k in "max_connections time_zone system_time_zone sql_mode collation_server character_set_server lower_case_table_names max_allowed_packet transaction_isolation".split():
    cur.execute(f"select @@{k}"); print(f"DIFF::my.{k}={cur.fetchone()[0]}")
cur.execute("create table Users (id int auto_increment primary key, name varchar(20))")
cur.execute("insert into Users(name) values ('a'),('A')")
r = redis.Redis(port=int(os.environ["RPORT"]))
print("DIFF::redis.keys=%s" % r.dbsize()); print("DIFF::redis.maxclients=%s" % r.config_get("maxclients")["maxclients"])
r.set("x", 1); assert r.incr("x") == 2
cur.execute("select count(*) from users")   # planted: table names are case-sensitive on Linux
