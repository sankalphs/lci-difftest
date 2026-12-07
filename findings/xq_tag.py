#!/usr/bin/env python3
"""Tag-push differential run for one fixture.
Usage (from D:\\Coding\\lci-difftest): python findings/xq_tag.py <fixture> <tag>
Commits fixtures/<fixture> as a fresh commit, pushes ONLY refs/tags/<tag> (no branch), waits for the GitHub
runs, runs `lci run --json --os-policy strict --no-cache --tag <tag>` on Windows and WSL with the tag
checked out (detached), and writes out/<fixture>/report.md. Delete the tag afterwards.
"""
import json, os, shutil, subprocess, sys, tempfile, time, concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import difftest as d  # noqa: E402


def publish_tag(name, tag, mode='fresh'):
    src = os.path.join(d.ROOT, 'fixtures', name)
    tmp = tempfile.mkdtemp(prefix='xqtag-')
    shutil.copytree(src, tmp, dirs_exist_ok=True)
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(d.ROOT, '.gitattributes'), tmp)
    g = ['git', '-C', tmp]
    d.sh(g + ['init', '-q', '-b', 'xqtmp'])
    d.sh(g + ['config', 'core.autocrlf', 'false'])
    d.sh(g + ['add', '-A'])
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    subprocess.run(g + ['commit', '-qm', 'fixture ' + name + ' tag ' + tag], check=True, env=env)
    sha = d.sh(g + ['rev-parse', 'HEAD']).strip()
    push = ['git', '-c', 'http.postBuffer=1048576', '-C', tmp, 'push', '-q']
    if mode == 'mid':
        open(os.path.join(tmp, 'CHILD.txt'), 'w').write('child\n')
        d.sh(g + ['add', '-A'])
        subprocess.run(g + ['commit', '-qm', 'child of ' + tag], check=True, env=env)
    if mode in ('tip', 'mid'):
        d.sh(push + ['--force', d.URL, 'HEAD:refs/heads/fx/' + name])
        print('pushed branch fx/' + name, flush=True)
        time.sleep(20)  # two separate pushes, as a developer does
    d.sh(push + [d.URL, f'{sha}:refs/tags/{tag}'])
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump({'name': name, 'branch': tag, 'sha': sha, 'pushed': time.time(), 'tag': tag},
              open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('pushed tag', tag, sha[:10], flush=True)


def win(name, tag):
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'windows.json')
    subprocess.run([sys.executable, os.path.join(HERE, 'xq_local.py'), d.URL, tag, m['sha'], out, '--tag', tag],
                   check=True, env=dict(os.environ, XQ_TAG=tag,
                                        PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH']))
    print('win done', flush=True)


def linux(name, tag):
    m = d.meta(name)
    out = d.wsl_path(os.path.join(d.out_dir(name), 'linux.json'))
    script = d.wsl_path(os.path.join(HERE, 'xq_local.py'))
    cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; export XQ_TAG={tag}; cd ~; '
           f"python3 '{script}' '{d.URL}' '{tag}' '{m['sha']}' '{out}' --tag '{tag}'")
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux done', flush=True)


if __name__ == '__main__':
    name, tag = sys.argv[1], sys.argv[2]
    publish_tag(name, tag, sys.argv[3] if len(sys.argv) > 3 else 'fresh')
    with cf.ThreadPoolExecutor(3) as ex:
        futs = [ex.submit(win, name, tag), ex.submit(linux, name, tag), ex.submit(d.gh, name)]
        for f in futs:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e, flush=True)
    d.compare(name)
