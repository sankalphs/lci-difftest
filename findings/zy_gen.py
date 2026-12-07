"""Generate the zy-* fixtures (JS action lifecycle: pre/main/post, pre-if/post-if, state).

Usage: python findings/zy_gen.py <fixture> [...]   (writes fixtures/<fixture>)
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures")

LIB = r"""const fs = require('fs');
const path = require('path');
function norm(p) {
  try { p = fs.realpathSync(p); } catch (e) { p = path.resolve(p); }
  return process.platform === 'win32' ? p.toLowerCase() : p;
}
module.exports = function (phase, dir) {
  const e = process.env;
  const tag = e.INPUT_TAG || 'notag';
  const k = `${tag}_${phase}`;
  const d = (n, v) => console.log(`DIFF::${k}_${n}=${v}`);
  const of = path.join(e.RUNNER_TEMP, `zy-order-${e.GITHUB_JOB}.txt`);
  fs.appendFileSync(of, `${phase}:${tag}\n`);
  d('seq', fs.readFileSync(of, 'utf8').trim().split(/\r?\n/).join(','));
  d('action', e.GITHUB_ACTION === undefined ? 'unset' : e.GITHUB_ACTION);
  d('actpath', e.GITHUB_ACTION_PATH === undefined ? 'unset' : String(norm(e.GITHUB_ACTION_PATH) === norm(dir)));
  d('cwd_ws', String(norm(process.cwd()) === norm(e.GITHUB_WORKSPACE)));
  const pick = (pre) => Object.keys(e).filter((x) => x.startsWith(pre)).sort()
    .map((x) => `${x}:${JSON.stringify(e[x])}`).join(';');
  d('inputs', pick('INPUT_'));
  d('state', pick('STATE_'));
  d('zyenv', pick('ZY_'));
  d('path', e.PATH.split(path.delimiter).filter((p) => /zy-/.test(p)).map((p) => path.basename(p)).join(','));
  fs.appendFileSync(e.GITHUB_ENV, `ZY_${tag}_${phase}=1\n`);
  const pd = path.join(e.RUNNER_TEMP, `zy-${tag}-${phase}`);
  fs.mkdirSync(pd, { recursive: true });
  fs.appendFileSync(e.GITHUB_PATH, pd + '\n');
  fs.appendFileSync(e.GITHUB_OUTPUT, `${phase}_out=${tag}-${phase}\n`);
  fs.appendFileSync(e.GITHUB_STATE, `${phase}_plain=a=b==c\n${phase}_multi<<ZYEOF\nl1\nl2=x\nZYEOF\n`);
  console.log(`::save-state name=${phase}_cmd::cmd%0Av=1`);
  console.log(`::warning title=zy ${tag}::${k} warn`);
  fs.appendFileSync(e.GITHUB_STEP_SUMMARY, `zy ${k}\n`);
  const fail = (e.INPUT_FAIL || '').split(',');
  if (fail.includes(phase)) {
    console.log(`::error::${k} planted`);
    process.exitCode = 1;
  }
};
"""


def phase_js(phase):
    return f"require(require('path').join(__dirname, '..', 'zylib', 'lib.js'))('{phase}', __dirname);\n"


def node_action(name, using="node20", pre_if=None, post_if=None, pre=True, post=True):
    lines = [f"name: {name}", "description: zy lifecycle action", "inputs:",
             "  tag: {description: tag, required: true}",
             "  fail: {description: phases that fail, default: ''}",
             "  dyn: {description: dynamic, default: ''}",
             "  late: {description: late env, default: ''}",
             "  job: {description: job default, default: '${{ github.job }}'}",
             "outputs:",
             "  pre_out: {description: pre}",
             "  main_out: {description: main}",
             "runs:", f"  using: {using}"]
    if pre:
        lines.append("  pre: pre.js")
    if pre_if:
        lines.append(f"  pre-if: {pre_if}")
    lines.append("  main: main.js")
    if post:
        lines.append("  post: post.js")
    if post_if:
        lines.append(f"  post-if: {post_if}")
    files = {"action.yml": "\n".join(lines) + "\n", "main.js": phase_js("main")}
    if pre:
        files["pre.js"] = phase_js("pre")
    if post:
        files["post.js"] = phase_js("post")
    return files


def comp_action(fx):
    return {"action.yml": f"""name: comp
description: composite that calls node actions with pre/post
inputs:
  tag: {{description: tag, required: true}}
runs:
  using: composite
  steps:
    - id: inner
      uses: sankalphs/lci-difftest/.github/actions/life@fx/{fx}
      with: {{tag: '${{{{ inputs.tag }}}}r'}}
    - uses: ./.github/actions/life
      with: {{tag: '${{{{ inputs.tag }}}}l'}}
    - shell: bash
      run: echo "DIFF::${{{{ inputs.tag }}}}_inner_out=${{{{ steps.inner.outputs.pre_out }}}}|${{{{ steps.inner.outputs.main_out }}}}"
"""}


def actions(fx):
    acts = {
        "life": node_action("life"),
        "life24": node_action("life24", using="node24"),
        "psucc": node_action("psucc", using="node24", post_if="success()"),
        "pfail": node_action("pfail", post_if="failure()"),
        "pcanc": node_action("pcanc", post_if="cancelled()"),
        "plate": node_action("plate", post_if="env.ZY_LATE == 'set'"),
        "pinput": node_action("pinput", post_if="inputs.tag == 'PI'"),
        "pstep": node_action("pstep", post_if="steps.late.outcome == 'success'"),
        "prenvjob": node_action("prenvjob", pre_if="env.ZY_JOB == 'yes'"),
        "prenvstep": node_action("prenvstep", pre_if="env.ZY_PRE == 'on'"),
        "prerunner": node_action("prerunner", pre_if="runner.os == 'Windows'"),
        "presteps": node_action("presteps", pre_if="steps.a.outcome == 'success'"),
        "prefalse": node_action("prefalse", pre_if="false"),
        "comp": comp_action(fx),
    }
    return acts


R = "sankalphs/lci-difftest/.github/actions/{a}@fx/{fx}"

HEAD = """name: {fx}
on: push
"""

MATRIX = """    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
"""

WORKFLOWS = {
    "zy-js-life": """jobs:
  order:
MATRIX    env: {ZY_JOB: 'yes'}
    steps:
      - uses: actions/checkout@v4
      - id: a
        uses: R(life)
        with: {tag: A, dyn: '${{ steps.c.outputs.main_out }}x', late: '${{ env.ZY_LATE }}'}
      - uses: R(life24)
        with: {tag: B}
      - id: c
        uses: ./.github/actions/life
        with: {tag: C}
      - id: s
        if: false
        uses: R(life)
        with: {tag: S}
      - id: pe
        uses: R(prenvstep)
        env: {ZY_PRE: 'on'}
        with: {tag: PE}
      - id: pj
        uses: R(prenvjob)
        with: {tag: PJ}
      - id: pr
        uses: R(prerunner)
        with: {tag: PR}
      - id: ps
        uses: R(presteps)
        with: {tag: PS}
      - id: pf
        uses: R(prefalse)
        with: {tag: PF}
      - id: pl
        uses: R(plate)
        with: {tag: PL}
      - id: show
        shell: bash
        run: |
          echo "DIFF::show_a=${{ steps.a.outputs.pre_out }}|${{ steps.a.outputs.main_out }}"
          echo "DIFF::show_pe=${{ steps.pe.outputs.pre_out }}|${{ steps.pe.outputs.main_out }}"
          echo "DIFF::show_s=${{ steps.s.outcome }}|${{ steps.s.outputs.pre_out }}"
          echo "DIFF::show_env=$(env | grep '^ZY_' | cut -d= -f1 | sort | tr '\\n' ,)"
          echo "DIFF::show_path=$(echo "$PATH" | tr ':' '\\n' | grep 'zy-' | sed 's#.*/##' | tr '\\n' ,)"
      - id: late
        shell: bash
        run: echo "ZY_LATE=set" >> "$GITHUB_ENV"
""",
    "zy-js-fail": """jobs:
  prefail:
MATRIX    steps:
      - uses: R(life)
        with: {tag: P1, fail: pre}
      - uses: R(life)
        with: {tag: P2}
      - shell: bash
        run: echo "DIFF::prefail_main=ran"
      - if: always()
        shell: bash
        run: echo "DIFF::prefail_always=ran"
  mainfail:
MATRIX    steps:
      - uses: R(psucc)
        with: {tag: SU}
      - uses: R(pfail)
        with: {tag: FA}
      - uses: R(pcanc)
        with: {tag: CA}
      - uses: R(pinput)
        with: {tag: PI}
      - uses: R(pstep)
        with: {tag: PT}
      - id: late
        shell: bash
        run: echo ok
      - uses: R(life)
        with: {tag: MF, fail: main}
      - uses: R(life)
        with: {tag: NX}
      - uses: R(presteps)
        with: {tag: NS}
  postfail:
MATRIX    steps:
      - uses: R(psucc)
        with: {tag: Y}
      - uses: R(life)
        with: {tag: PX, fail: post}
      - shell: bash
        run: echo "DIFF::postfail_main=ran"
  coe_pre:
MATRIX    steps:
      - uses: R(psucc)
        with: {tag: CPRS}
      - continue-on-error: true
        uses: R(life)
        with: {tag: CPR, fail: pre}
      - shell: bash
        run: echo "DIFF::coe_pre_after=ran"
  coe_main:
MATRIX    steps:
      - uses: R(psucc)
        with: {tag: CMAS}
      - continue-on-error: true
        uses: R(life)
        with: {tag: CMA, fail: main}
      - shell: bash
        run: echo "DIFF::coe_main_after=ran"
  coe_post:
MATRIX    steps:
      - uses: R(psucc)
        with: {tag: CPOS}
      - continue-on-error: true
        uses: R(life)
        with: {tag: CPO, fail: post}
      - shell: bash
        run: echo "DIFF::coe_post_after=ran"
  passes:
MATRIX    steps:
      - uses: R(psucc)
        with: {tag: OK}
""",
    "zy-js-comp": """jobs:
  comp:
MATRIX    steps:
      - uses: actions/checkout@v4
      - id: lc
        uses: ./.github/actions/comp
        with: {tag: LC}
      - id: rc
        uses: R(comp)
        with: {tag: RC}
      - shell: bash
        run: echo "DIFF::comp_show=$(env | grep '^ZY_' | cut -d= -f1 | sort | tr '\\n' ,)"
""",
}


def gen(fx):
    base = os.path.join(ROOT, fx)
    files = {}
    for name, fs_ in actions(fx).items():
        for fn, body in fs_.items():
            files[f".github/actions/{name}/{fn}"] = body
    files[".github/actions/zylib/lib.js"] = LIB
    wf = WORKFLOWS[fx].replace("MATRIX", MATRIX)
    import re
    wf = re.sub(r"R\((\w+)\)", lambda m: R.format(a=m.group(1), fx=fx), wf)
    files[f".github/workflows/{fx}.yml"] = HEAD.format(fx=fx) + wf
    files[".lci.yml"] = "remote_actions: true\n"
    files["difftest.json"] = "{}\n"
    files["README.md"] = f"# {fx}\n\nJS action lifecycle fixture (zy). Generated by findings/zy_gen.py.\n"
    for rel, body in files.items():
        p = os.path.join(base, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
    print(fx, len(files), "files")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        fx, _, body = arg.partition("=")
        if body:
            WORKFLOWS[fx] = WORKFLOWS[body]
        gen(fx)
