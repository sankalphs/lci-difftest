import os, shutil, sys

print("DIFF::tty%s=%s %s %s" % (len(os.environ.get("_N", "")), sys.stdin.isatty(), sys.stdout.isatty(), sys.stderr.isatty()))
print("DIFF::size%s=%s" % (len(os.environ.get("_N", "")), tuple(shutil.get_terminal_size()),))
print("DIFF::enc%s=%s %s" % (len(os.environ.get("_N", "")), sys.stdout.encoding, sys.getfilesystemencoding()))
print("DIFF::env=%s" % ",".join("%s:%s" % (k, os.environ.get(k)) for k in ("CI", "NO_COLOR", "FORCE_COLOR", "COLUMNS")))
