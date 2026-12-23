import tempfile

d = tempfile.mkdtemp(prefix="ma-convert-")   # planted bug: the folder is never removed
print("converted")
