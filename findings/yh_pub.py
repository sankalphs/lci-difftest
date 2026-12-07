#!/usr/bin/env python3
"""harness/u_pub.py, but plan "git" also pushes a lightweight tag <name>-head and an annotated
tag <name>-ahead at the head commit (the tested commit). Usage as u_pub.py:
    python findings/yh_pub.py all <fixture>...
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import u_pub  # noqa: E402

_plan_git = u_pub.plan_git


def plan_git(name, src):
    extra = [f'{name}-head', f'{name}-ahead']
    tmp0 = u_pub.new_repo('fx/' + name)
    u_pub.delete(tmp0, *['refs/tags/' + t for t in extra])
    tmp, c2, info = _plan_git(name, src)
    u_pub.g(tmp, 'tag', extra[0], c2)
    u_pub.g(tmp, 'tag', '-a', extra[1], '-m', 'head release', c2,
            env=dict(os.environ, GIT_COMMITTER_NAME=u_pub.P[0], GIT_COMMITTER_EMAIL=u_pub.P[1],
                     GIT_COMMITTER_DATE=u_pub.P[2]))
    u_pub.push(tmp, *[f'refs/tags/{t}:refs/tags/{t}' for t in extra])
    info['tags'] += extra
    return tmp, c2, info


u_pub.plan_git = plan_git

if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        u_pub.run_all(names)
    else:
        for n in names:
            {'publish': u_pub.publish, 'gh': u_pub.d.gh, 'win': u_pub.win, 'linux': u_pub.linux,
             'compare': u_pub.d.compare}[cmd](n)
