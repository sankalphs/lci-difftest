#!/usr/bin/env python3
"""Lists fixtures that have a red job on GitHub (out/<name>/gh.json) and no command that changes the machine."""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = re.compile(r'sudo|\bapt(-get)?\b|npm (i|install|link|ci).* -g|npm -g|--global|--location|corepack|yarn (global|link)|prune|swapoff|sysctl|/etc/|/usr/(local|bin|lib|share)|/opt/|gem install|zef|cargo install|rustup|ssh-agent|tmux|pkill|killall|toJSON\(secrets\)|systemctl|service |docker (system|rm|stop|kill|compose|run|network|volume)|remote_actions|mkfs|mount|chown|useradd|/var/|dd if|ulimit|shm|stress|:\(\)|crontab|git config --(global|system)|\$HOME|~/|HOME:|HOME=|kill |windows-|macos', re.I)


def main():
    out = []
    for p in sorted(glob.glob(ROOT + '/out/*/gh.json')):
        n = p.split('/')[-2]
        if n.startswith(('ms-', 'mw-', 'pm-min-loop', 'pm-min-shimstop', 'pr-log1', 'ma-', 'vm-')): continue
        try: g = json.load(open(p))
        except ValueError: continue
        red = [k for k, v in g['jobs'].items() if v['conclusion'] == 'failure']
        if not red or not os.path.isdir(f'{ROOT}/fixtures/{n}'): continue
        txt, size = '', 0
        for d, _, fs in os.walk(f'{ROOT}/fixtures/{n}'):
            for f in fs:
                q = d + '/' + f
                if os.path.islink(q) or not os.path.isfile(q): continue
                size += os.path.getsize(q)
                if os.path.getsize(q) < 300000: txt += open(q, errors='replace').read() + '\n'
        if BAD.search(txt) or size > 2_000_000: continue
        out.append((n, len(red), len(g['jobs'])))
    return out


if __name__ == '__main__':
    o = main(); print(len(o), sum(x[1] for x in o)); print(' '.join(f'{a}:{b}/{c}' for a, b, c in o))
