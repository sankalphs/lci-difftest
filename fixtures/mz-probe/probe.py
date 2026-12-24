"""Prints the state of the step process: DIFF::<place>.<key>=<value>."""
import hashlib, os, resource, signal, stat, sys
P = sys.argv[1]


def out(k, v):
    print('DIFF::%s.%s=%s' % (P, k, v), flush=True)


def kind(fd):
    try:
        m = os.fstat(fd).st_mode
    except OSError:
        return 'closed'
    for n in ('REG', 'FIFO', 'CHR', 'SOCK', 'DIR'):
        if getattr(stat, 'S_IS' + n)(m):
            return n
    return 'other'


fds = sorted(int(f) for f in os.listdir('/proc/self/fd'))
fds = [f for f in fds if os.path.exists('/proc/self/fd/%d' % f)]
out('fds', ' '.join('%d:%s' % (f, kind(f)) for f in fds))
out('tty', ' '.join(str(os.isatty(f)) for f in (0, 1, 2)))
try:
    os.close(os.open('/dev/tty', os.O_RDWR | os.O_NOCTTY))
    out('devtty', 'open')
except OSError as e:
    out('devtty', e.strerror)
u = os.umask(0); os.umask(u)
out('umask', '%04o' % u)
for n in ('NOFILE', 'NPROC', 'STACK', 'CORE', 'FSIZE', 'AS', 'DATA', 'MEMLOCK', 'CPU', 'SIGPENDING', 'MSGQUEUE', 'NICE', 'RTPRIO', 'LOCKS'):
    n2 = 'RLIMIT_' + n
    if hasattr(resource, n2):
        out('ulimit.' + n, '%s/%s' % resource.getrlimit(getattr(resource, n2)))
out('nice', os.nice(0))
out('sched', os.sched_getscheduler(0))
out('cpus', len(os.sched_getaffinity(0)))
out('oom', open('/proc/self/oom_score_adj').read().strip())
for line in open('/proc/%d/status' % os.getppid()):
    k, v = line.rstrip('\n').split(':', 1)
    if k in ('SigBlk', 'SigIgn', 'CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb', 'NoNewPrivs', 'Seccomp', 'Groups'):
        out('parent.' + k, v.strip())
out('leader', 'sid=%s pgid=%s' % (os.getsid(0) == os.getppid(), os.getpgid(0) == os.getppid()))
out('cwd', os.getcwd() == os.environ.get('GITHUB_WORKSPACE'))
out('pwd', os.environ.get('PWD') == os.getcwd())
out('hasttysize', os.environ.get('COLUMNS'))
for k in sorted(os.environ):
    v = os.environ[k]
    out('env.' + k, v if len(v) < 60 and '/' not in v and 'GITHUB' not in k else 'sha:' + hashlib.sha256(v.encode()).hexdigest()[:8])
for i, p in enumerate(os.environ['PATH'].split(':')):
    out('path.%02d' % i, p)
