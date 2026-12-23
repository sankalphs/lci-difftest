import os, signal, sys, time
t = os.environ['RUNNER_TEMP']


def h(n, _):
    open(t + '/sig', 'a').write(signal.Signals(n).name + '\n')
    sys.exit(0)


signal.signal(signal.SIGINT, h)
signal.signal(signal.SIGTERM, h)
open(t + '/up', 'w').close()
time.sleep(100)
