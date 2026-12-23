import ctypes.util, dbm, hashlib, importlib, locale, os, sqlite3, ssl, sys, sysconfig, zlib

c = sqlite3.connect(":memory:")
o = {r[0] for r in c.execute("pragma compile_options")}
for k in ("ENABLE_FTS5", "ENABLE_FTS3", "ENABLE_FTS4", "ENABLE_RTREE", "ENABLE_MATH_FUNCTIONS", "ENABLE_COLUMN_METADATA", "ENABLE_UPDATE_DELETE_LIMIT", "ENABLE_DBSTAT_VTAB",
          "ENABLE_STMTVTAB", "SOUNDEX", "SECURE_DELETE", "USE_URI", "ENABLE_SESSION", "ENABLE_PREUPDATE_HOOK", "LIKE_DOESNT_MATCH_BLOBS", "ENABLE_UNLOCK_NOTIFY"):
    print("DIFF::opt_%s=%s" % (k, k in o))
if hasattr(c, "getlimit"):
    print("DIFF::maxvar=%s" % c.getlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER))
print("DIFF::loadext=%s ser=%s" % (hasattr(c, "enable_load_extension"), hasattr(c, "serialize")))
c.execute("create table u(id integer primary key, status text)"); c.execute("insert into u values (1,'active')")


def t(k, q):
    try:
        print("DIFF::q_%s=%s" % (k, c.execute(q).fetchall()))
    except Exception as e:
        print("DIFF::q_%s=ERR %s" % (k, e))


t("dq", 'select count(*) from u where status = "active"')
t("limit", "delete from u where status='x' limit 1")
t("soundex", "select soundex('robert')")
t("math", "select round(ln(10),4)")
t("fts5", "create virtual table f using fts5(x)")
t("dbstat", "select count(*)>=0 from dbstat")
t("vars", "select 1")
for m in ("readline", "tkinter", "curses", "_gdbm", "_dbm", "lzma", "bz2", "ctypes", "ensurepip", "idlelib", "lib2to3", "test.support", "_crypt", "nis", "spwd", "_uuid", "compression.zstd", "pyexpat", "turtledemo"):
    try:
        importlib.import_module(m); print("DIFF::m_%s=yes" % m)
    except ImportError as e:
        print("DIFF::m_%s=no" % m)
for h in ("md4", "ripemd160", "whirlpool", "sm3", "sha512_256", "blake2b"):
    try:
        hashlib.new(h, b""); print("DIFF::h_%s=yes" % h)
    except ValueError:
        print("DIFF::h_%s=no" % h)
print("DIFF::dbm=%s" % dbm._names)
d = dbm.open("t_db", "n"); d[b"a"] = b"1"; d.close(); print("DIFF::whichdb=%s" % dbm.whichdb("t_db"))
print("DIFF::lib=%s %s" % (ctypes.util.find_library("sqlite3"), ctypes.util.find_library("c")))
print("DIFF::ssl=%s" % ssl.OPENSSL_VERSION.split(".")[0])
print("DIFF::cfg_=%s" % [sysconfig.get_config_var(k) for k in ("EXT_SUFFIX", "SOABI", "MULTIARCH", "Py_ENABLE_SHARED", "CC", "CXX", "Py_GIL_DISABLED", "WITH_DOC_STRINGS")])
print("DIFF::zlib=%s" % (zlib.ZLIB_RUNTIME_VERSION == zlib.ZLIB_VERSION))
print("DIFF::crc=%s" % hashlib.sha256(zlib.compress(b"abc" * 1000, 9)).hexdigest()[:12])
print("DIFF::tz=%s" % (__import__("zoneinfo").TZPATH,))
import readline
print("DIFF::rl=%s" % ("libedit" in (readline.__doc__ or "")))
import multiprocessing, platform, site
print("DIFF::misc=%s %s %s" % (multiprocessing.get_start_method(), platform.libc_ver()[0], platform.python_implementation()))
print("DIFF::pgo=%s" % ("--enable-optimizations" in (sysconfig.get_config_var("CONFIG_ARGS") or "")))
print("DIFF::utc=%s" % __import__("time").tzname[0])
print("DIFF::cafile=%s" % (len(ssl.create_default_context().get_ca_certs()) > 50))
print("DIFF::locale=%s" % (locale.getencoding() if hasattr(locale, "getencoding") else locale.getpreferredencoding(False)))
