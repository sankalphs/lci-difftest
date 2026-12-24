import resource
print("limit", resource.getrlimit(resource.RLIMIT_NOFILE))
fs = [open("/dev/null") for _ in range(5000)]      # planted bug: files are never closed
print("DIFF::opened=%d" % len(fs))
