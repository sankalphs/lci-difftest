import os, urllib.parse
import pg8000.dbapi

def connect():
    u = urllib.parse.urlparse(os.environ["DATABASE_URL"])
    return pg8000.dbapi.connect(user=u.username, password=u.password, host=u.hostname, port=u.port or 5432, database=u.path[1:])
