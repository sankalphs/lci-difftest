"""WQ: publish fixtures/wq-msg* with several commits whose messages are kept verbatim.

python findings/wq_pub.py <fixture>      (then: python harness/difftest.py win linux gh compare ...)
The commit messages come from MSGS (oldest first); the files are in the first commit.
"""
import json, os, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import difftest as d  # noqa: E402

MSGS2 = [
    'fixture files\n',
    'record\x1eseparator inside\n',
    'two\x1e\x1eseparators\n\nbody\x1eline\n',
    'plain middle commit\n',
    'head commit\n',
]

MSGS = [
    'fixture files\n',
    'subject with trailing spaces   \n\nbody line\n\n\n',
    '\n\nleading blank lines\n',
    'crlf subject\r\n\r\ncrlf body\r\n',
    'record\x1eseparator inside\n',
    'no newline at end',
    'head: tab\tand spaces   \n  indented body\n\n',
]


def publish(name, msgs=None, ff=False):
    msgs = msgs or MSGS
    src = os.path.join(d.ROOT, 'fixtures', name)
    tmp = tempfile.mkdtemp(prefix='wq-')
    shutil.copytree(src, tmp, dirs_exist_ok=True)
    shutil.copy(os.path.join(d.ROOT, '.gitattributes'), tmp)
    g = ['git', '-C', tmp]
    d.sh(g + ['init', '-q', '-b', 'fx/' + name])
    d.sh(g + ['config', 'core.autocrlf', 'false'])
    d.sh(g + ['add', '-A'])
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    mf = os.path.join(tempfile.mkdtemp(prefix='wqm-'), 'msg')
    shas = []
    for i, m in enumerate(msgs):
        with open(mf, 'wb') as f:
            f.write(m.encode('utf-8'))
        subprocess.run(g + ['commit', '-q', '--allow-empty', '--cleanup=verbatim', '-F', mf], check=True, env=env)
        shas.append(d.sh(g + ['rev-parse', 'HEAD']).strip())
    sha = shas[-1]
    before = None
    if ff:  # push the first commit, then fast-forward: lci sees origin/<branch> = first commit
        d.sh(['git', '-c', 'http.postBuffer=1048576', '-C', tmp, 'push', '-q', '--force', d.URL, shas[0] + ':refs/heads/fx/' + name])
        before = shas[0]
        time.sleep(5)
    for attempt in range(3):
        try:
            d.sh(['git', '-c', 'http.postBuffer=1048576', '-C', tmp, 'push', '-q', '--force', d.URL, 'fx/' + name])
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(10)
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(os.path.dirname(mf), ignore_errors=True)
    json.dump({'name': name, 'branch': 'fx/' + name, 'sha': sha, 'pushed': time.time(), 'u': {'before': before}},
              open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, sha[:10])


for n in sys.argv[1:]:
    if n.startswith('wq-msg2') or n.startswith('wq-min-rs'):
        publish(n, MSGS2, ff=True)
    else:
        publish(n)
