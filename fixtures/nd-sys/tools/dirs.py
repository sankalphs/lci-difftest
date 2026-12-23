import os, pathlib, stat, sys, tempfile

def m(p):
    return oct(stat.S_IMODE(os.stat(p).st_mode))[2:]

W, T = os.environ["GITHUB_WORKSPACE"], os.environ["RUNNER_TEMP"]
print("DIFF::tmpdir_same_fs_as_tmp=%s" % (os.stat(tempfile.gettempdir()).st_dev == os.stat("/tmp").st_dev))
print("DIFF::modes=ws:%s temp:%s home_w:%s umask:%o" % (m(W), m(T), os.access(os.path.expanduser("~"), os.W_OK), (lambda u: (os.umask(u), u)[1])(os.umask(0))))
print("DIFF::ws_is_real=%s" % (os.path.realpath(W) == W))
print("DIFF::temp_is_real=%s" % (os.path.realpath(T) == T))
print("DIFF::pwd=%s" % (os.environ.get("PWD") == os.getcwd() == W))
s = pathlib.Path(tempfile.gettempdir()) / "a-tool-with-a-rather-long-name-0123456789/run/control/socket"
s.parent.mkdir(parents=True, exist_ok=True)
import socket
try:
    k = socket.socket(socket.AF_UNIX); k.bind(str(s)); print("DIFF::longsock=ok"); k.close(); s.unlink()
except OSError as e:
    print("DIFF::longsock=%s" % e)
d = pathlib.Path(W) / "deep"
for i in range(12):
    d = d / ("segment-%02d-with-a-long-name-for-the-path" % i)
d.mkdir(parents=True, exist_ok=True); (d / "file.txt").write_text("x"); print("DIFF::deep=%d" % (len(str(d)) - len(W)))
os.makedirs("ro", exist_ok=True); open("ro/f", "w").write("1"); os.chmod("ro/f", 0o444)
