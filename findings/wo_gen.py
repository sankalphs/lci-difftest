"""WO load cases: one workflow file per case (GitHub refuses per file).

  python findings/wo_gen.py <fixture>     writes fixtures/<fixture>/.github/workflows/*.yml

Callees are named called-<case>.yml; findings/wo_files.py keeps for each case only the callees it uses.
"""
import os, sys

JOB = """  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""


def wf(name, body, top=""):
    return f"name: {name}\non: push\n{top}jobs:\n{body}"


CASES = {}
CALLEES = {}

# A. expression keys with a context that the position forbids
CASES["wfenvkey"] = wf("wfenvkey", JOB, "env:\n  ${{ runner.os }}_K: v\n")
CASES["jobenvkey"] = wf("jobenvkey", """  j:
    runs-on: ubuntu-latest
    env:
      ${{ steps.x.outputs.y }}_K: v
    steps:
      - run: echo ok
""")
CASES["matkey"] = wf("matkey", """  j:
    strategy:
      matrix:
        ${{ env.WO_K }}: [a]
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["outkey"] = wf("outkey", """  j:
    runs-on: ubuntu-latest
    outputs:
      ${{ env.WO_K }}: v
    steps:
      - run: echo ok
""")
CASES["withkey"] = wf("withkey", """  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ${{ secrets.WO_K }}: v
""")

# B. called workflows
CALL = """  c:
    uses: ./.github/workflows/called-{n}.yml
{extra}"""
CALLEE_JOB = """  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""


def callee(n, body=CALLEE_JOB, oncall="  workflow_call:\n", top=""):
    CALLEES[n] = f"name: called-{n}\non:\n{oncall}{top}jobs:\n{body}"


def caller(case, n, extra=""):
    CASES[case] = wf(case, CALL.format(n=n, extra=extra))


callee("ok")
callee("jobif", """  j:
    if: env.WO_X == 'a'
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
caller("calleejobif", "jobif")
callee("outneeds", oncall="""  workflow_call:
    outputs:
      v:
        value: ${{ needs.j.outputs.v }}
""")
caller("calleeoutneeds", "outneeds")
callee("outsteps", oncall="""  workflow_call:
    outputs:
      v:
        value: ${{ steps.x.outputs.v }}
""")
caller("calleeoutsteps", "outsteps")
callee("outjobs", oncall="""  workflow_call:
    outputs:
      v:
        value: ${{ jobs.j.result }}
""")
caller("calleeoutjobs", "outjobs")
callee("defenv", oncall="""  workflow_call:
    inputs:
      i:
        type: string
        default: ${{ env.WO_X }}
""")
caller("calleedefenv", "defenv")
callee("defsec", oncall="""  workflow_call:
    inputs:
      i:
        type: string
        default: ${{ secrets.WO_X }}
""")
caller("calleedefsec", "defsec")
callee("defgh", oncall="""  workflow_call:
    inputs:
      i:
        type: string
        default: ${{ github.ref }}
""")
caller("calleedefgh", "defgh")
callee("runname", top="run-name: ${{ env.WO_X }}\n")
caller("calleerunname", "runname")
callee("wfenv", top="env:\n  K: ${{ runner.os }}\n")
caller("calleewfenv", "wfenv")
callee("stepif", """  j:
    runs-on: ubuntu-latest
    steps:
      - if: secrets.WO_X != ''
        run: echo ok
""")
caller("calleestepif", "stepif")
callee("inp", oncall="""  workflow_call:
    inputs:
      i:
        type: string
        required: false
""")
caller("withenv", "inp", "    with:\n      i: ${{ env.WO_X }}\n")
caller("withsec", "inp", "    with:\n      i: ${{ secrets.WO_X }}\n")
caller("withmatrix", "inp", "    strategy:\n      matrix:\n        m: [a]\n    with:\n      i: ${{ matrix.m }}\n")
caller("withsteps", "inp", "    with:\n      i: ${{ steps.x.outputs.y }}\n")
callee("sec", oncall="""  workflow_call:
    secrets:
      s:
        required: false
""")
caller("secenv", "sec", "    secrets:\n      s: ${{ env.WO_X }}\n")
caller("secsec", "sec", "    secrets:\n      s: ${{ secrets.WO_X }}\n")
caller("secrunner", "sec", "    secrets:\n      s: ${{ runner.os }}\n")
caller("callif", "ok", "    if: env.WO_X == ''\n")
caller("callname", "ok", "    name: n-${{ env.WO_X }}\n")
caller("callconc", "ok", "    concurrency: g-${{ env.WO_X }}\n")
caller("callstrat", "ok", "    strategy:\n      max-parallel: ${{ env.WO_X }}\n      matrix:\n        m: [a]\n")

# C. container / services keys (job never runs)
CJ = """  j:
    if: false
    runs-on: ubuntu-latest
{x}    steps:
      - run: echo ok
"""


def cj(case, x, top=""):
    CASES[case] = wf(case, CJ.format(x=x), top)


cj("credmatrix", """    strategy:
      matrix:
        p: [a]
    container:
      image: ghcr.io/x/y:1
      credentials:
        username: u
        password: ${{ matrix.p }}
""")
cj("credneeds", """    container:
      image: ghcr.io/x/y:1
      credentials:
        username: u
        password: ${{ needs.z.outputs.p }}
""")
cj("credenv", """    env:
      P: p
    container:
      image: ghcr.io/x/y:1
      credentials:
        username: u
        password: ${{ env.P }}
""")
cj("credsteps", """    container:
      image: ghcr.io/x/y:1
      credentials:
        username: u
        password: ${{ steps.x.outputs.p }}
""")
cj("svccredmatrix", """    strategy:
      matrix:
        p: [a]
    services:
      s:
        image: ghcr.io/x/y:1
        credentials:
          username: u
          password: ${{ matrix.p }}
""")
cj("contenvsteps", """    container:
      image: ubuntu:24.04
      env:
        K: ${{ steps.x.outputs.p }}
""")
cj("contenvrunner", """    container:
      image: ubuntu:24.04
      env:
        K: ${{ runner.os }}
""")
cj("contenvjob", """    container:
      image: ubuntu:24.04
      env:
        K: ${{ job.status }}
""")
cj("svcimageenv", """    services:
      s:
        image: ${{ env.WO_X }}
""")
cj("contoptsecrets", """    container:
      image: ubuntu:24.04
      options: ${{ secrets.WO_X }}
""")
cj("svcportsmatrix", """    strategy:
      matrix:
        p: ['80']
    services:
      s:
        image: nginx
        ports:
          - ${{ matrix.p }}
""")
cj("svcportsenv", """    services:
      s:
        image: nginx
        ports:
          - ${{ env.WO_X }}
""")
# D. environment
cj("envurlsecrets", """    environment:
      name: wo-env
      url: ${{ secrets.WO_X }}
""")
cj("envurlsteps", """    environment:
      name: wo-env
      url: ${{ steps.x.outputs.u }}
""")
cj("envnamerunner", """    environment:
      name: ${{ runner.os }}
""")
cj("envnameenv", """    environment: ${{ env.WO_X }}
""")
# E. cancel-timeout-minutes
cj("ctmenv", "    cancel-timeout-minutes: ${{ env.WO_X }}\n")
cj("ctmsteps", "    cancel-timeout-minutes: ${{ steps.x.outputs.t }}\n")
cj("ctmmatrix", "    strategy:\n      matrix:\n        t: [3]\n    cancel-timeout-minutes: ${{ matrix.t }}\n")
cj("ctmhash", "    cancel-timeout-minutes: ${{ hashFiles('x') }}\n")
# F. functions and contexts by position
cj("jobifjobs", "", "")
CASES["jobifjobs"] = wf("jobifjobs", """  j:
    if: jobs.j.result == ''
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["stepifsucc1"] = wf("stepifsucc1", """  j:
    runs-on: ubuntu-latest
    steps:
      - if: success(1)
        run: echo ok
""")
CASES["jobifsuccargs"] = wf("jobifsuccargs", """  j:
    if: success('a', 'b', 'c')
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["jobifalwaysarg"] = wf("jobifalwaysarg", """  j:
    if: always('x')
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["jobcoehash"] = wf("jobcoehash", """  j:
    continue-on-error: ${{ hashFiles('x') == '' }}
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["stepcoealways"] = wf("stepcoealways", """  j:
    runs-on: ubuntu-latest
    steps:
      - continue-on-error: ${{ always() }}
        run: echo ok
""")
CASES["steptmsuccess"] = wf("steptmsuccess", """  j:
    runs-on: ubuntu-latest
    steps:
      - timeout-minutes: ${{ success() && 3 || 4 }}
        run: echo ok
""")
CASES["stepwithfailure"] = wf("stepwithfailure", """  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: ${{ failure() && 2 || 1 }}
""")
CASES["stepcwdcancelled"] = wf("stepcwdcancelled", """  j:
    runs-on: ubuntu-latest
    steps:
      - working-directory: ${{ cancelled() && 'x' || '.' }}
        run: echo ok
""")
CASES["outputsalways"] = wf("outputsalways", """  j:
    runs-on: ubuntu-latest
    outputs:
      o: ${{ always() }}
    steps:
      - run: echo ok
""")
CASES["runslabelssteps"] = wf("runslabelssteps", """  j:
    runs-on:
      group: wo-none
      labels: ['${{ steps.x.outputs.l }}']
    if: false
    steps:
      - run: echo ok
""")
CASES["matincenv"] = wf("matincenv", """  j:
    strategy:
      matrix:
        include:
          - k: ${{ env.WO_X }}
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["failfastmatrix"] = wf("failfastmatrix", """  j:
    strategy:
      fail-fast: ${{ matrix.k == 'a' }}
      matrix:
        k: [a]
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["defshellsecrets"] = wf("defshellsecrets", """  j:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: ${{ secrets.WO_X }}
    steps:
      - run: echo ok
""")
CASES["defcwdrunner"] = wf("defcwdrunner", """  j:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ${{ runner.temp }}
    steps:
      - run: echo ok
""")
CASES["defcwdsteps"] = wf("defcwdsteps", """  j:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ${{ steps.x.outputs.d }}
    steps:
      - run: echo ok
""")
CASES["envctxupper"] = wf("envctxupper", """  j:
    if: ENV.WO_X == ''
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["envfnarg"] = wf("envfnarg", """  j:
    if: contains(toJSON(env), 'x')
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["envindex"] = wf("envindex", """  j:
    if: github[env.WO_X] == ''
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["twoexprname"] = wf("twoexprname", """  j:
    name: a-${{ github.ref }}-${{ runner.os }}
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["blockscalarif"] = wf("blockscalarif", """  j:
    if: >-
      ${{ github.ref != '' &&
      steps.x.outputs.y == '' }}
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""")
CASES["stepenvsteps"] = wf("stepenvsteps", """  j:
    runs-on: ubuntu-latest
    steps:
      - env:
          K: ${{ steps.x.outputs.y }}${{ job.status }}${{ runner.os }}${{ secrets.WO_X }}
        run: echo ok
""")
CASES["wfconcsecrets"] = wf("wfconcsecrets", JOB, "concurrency: g-${{ secrets.WO_X }}\n")
CASES["wfenvsecrets"] = wf("wfenvsecrets", JOB, "env:\n  K: ${{ secrets.WO_X }}\n")
CASES["runnamegithub"] = wf("runnamegithub", JOB, "run-name: r-${{ github.ref_name }}\n")
CASES["runnameneeds"] = wf("runnameneeds", JOB, "run-name: r-${{ needs.j.result }}\n")


def main(fx):
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures", fx, ".github", "workflows")
    os.makedirs(d, exist_ok=True)
    for k, v in CASES.items():
        open(os.path.join(d, k + ".yml"), "w", newline="\n").write(v)
    for k, v in CALLEES.items():
        open(os.path.join(d, "called-" + k + ".yml"), "w", newline="\n").write(v)
    print(len(CASES), "cases,", len(CALLEES), "callees")


if __name__ == "__main__":
    main(sys.argv[1])
