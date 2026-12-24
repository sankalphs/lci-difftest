# 200 watchers, as 200 .NET FileSystemWatcher objects or 200 node processes with fs.watch: each one is an inotify instance
import ctypes, os
c = ctypes.CDLL(None, use_errno=True)
fds = []
for i in range(200):
    fd = c.inotify_init1(0)
    if fd < 0: raise SystemExit(f'watcher {i}: {os.strerror(ctypes.get_errno())}')
    fds.append(fd)
print('200 watchers')
