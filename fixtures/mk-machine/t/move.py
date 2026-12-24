# A program that writes to the temp folder and then moves the result into place.
import os, sys, tempfile
for name, d in (("runner_temp", os.environ["RUNNER_TEMP"]), ("tmp", tempfile.gettempdir()), ("home", os.path.expanduser("~"))):
    f = os.path.join(d, "mk-move-%d" % os.getpid()); open(f, "w").close()
    try:
        os.rename(f, "moved"); r = "ok"
    except OSError as e:
        r = e.strerror; os.unlink(f)
    print("DIFF::%s=%s" % (name, r)); sys.exitcode = 0
