import p
names = [k for k in p.C]
half = names
s = "on: push\njobs:\n"
def job(n, steps):
    global s
    s += f"  {n}:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v5\n" + ''.join(steps)
step = lambda k: f"      - {{if: always(), run: python3 p.py {k}}}\n"
job('text', [step(k) for k in names if k not in ('group','debug','ann','blanks','unknown','echo','stop')])
job('cmds', [step(k) for k in ('group','debug','ann','blanks','unknown','echo','stop')])
sh = [
 ("xtrace", "set -x\necho a\nX=1 echo b\nfor i in 1 2 3; do echo $i; done\nls /nonexist || true\nset +x\necho end"),
 ("exit3", "echo last\nexit 3"),
 ("sig9", "echo k\nkill -9 $$"),
 ("sig15", "echo k\nkill $$"),
 ("notfound", "nosuchcmd_x arg"),
 ("syntax", "if then\nfi"),
 ("bg", "(for i in 1 2 3 4 5 6; do echo bg$i; sleep 0.5; done) &\necho fg"),
 ("bg2", "(sleep 8; echo late) &\necho fg"),
 ("multi", "for i in 1 2 3; do echo s$i; sh -c \"echo c$i >&2\"; python3 -c \"print('p$i')\"; done"),
 ("pipefail", "false | cat\necho no"),
 ("py", "python3 -c 'import nomod'"),
 ("perm", "echo x > f.sh; ./f.sh"),
 ("noexit", "printf 'x\\n\\n\\n'; exit 1"),
]
st = []
for k, b in sh:
    st.append(f"      - if: always()\n        name: s-{k}\n        run: |\n          echo '@@{k}'; sleep 0.3\n" + ''.join('          ' + l + '\n' for l in b.split('\n')))
st.append("      - {if: always(), name: s-nowd, working-directory: nodir, run: echo x}\n")
st.append("      - {if: always(), name: s-noshell, shell: 'nosh {0}', run: echo x}\n")
st.append("      - {if: always(), name: s-nofile, shell: python, run: 'import sys; print(\"@@pyshell\"); sys.exit(\"bad thing\")'}\n")
st.append("      - {if: always(), name: s-timeout, timeout-minutes: 0.05, run: 'echo @@timeout; sleep 0.3; echo before; sleep 60'}\n")
st.append("      - {if: always(), name: s-badfile, run: 'echo @@badfile; echo novalue >> $GITHUB_OUTPUT'}\n")
job('shell', st)
s += "  jobtimeout:\n    runs-on: ubuntu-latest\n    timeout-minutes: 1\n    steps:\n      - {run: 'echo @@jt; trap \"echo gotint\" INT; trap \"echo gotterm\" TERM; for i in $(seq 90); do echo t$i; sleep 1; done'}\n      - {if: always(), run: 'echo @@jt2; echo cleanup'}\n"
open('.github/workflows/w.yml', 'w').write(s)
