"""Generate the xf-* fixtures (timeouts and cancellation). Run: python findings/xf_gen.py <fixture>..."""
import os, sys, json

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures')

ACTIONS = {'pa': None, 'ps': 'success()', 'pf': 'failure()', 'pc': 'cancelled()'}

PHASE_JS = r"""const fs = require('fs');
const path = require('path');
const tag = process.env.INPUT_TAG || 'notag';
const phase = process.argv[2] || require('path').basename(process.argv[1], '.js');
console.log(`DIFF::${phase}_${tag}=ran`);
if (phase === 'post') {
  const f = path.join(process.env.RUNNER_TEMP, `xf_posts_${process.env.GITHUB_JOB}`);
  fs.appendFileSync(f, tag + '\n');
}
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='\n') as f:
        f.write(text)


def actions(fx):
    for name, cond in ACTIONS.items():
        d = os.path.join(fx, '.github', 'actions', name)
        y = (f"name: {name}\ndescription: xf post probe\ninputs:\n  tag: {{description: tag, default: {name}}}\n"
             f"runs:\n  using: node24\n  main: main.js\n  post: post.js\n")
        if cond:
            y += f"  post-if: {cond}\n"
        write(os.path.join(d, 'action.yml'), y)
        write(os.path.join(d, 'main.js'), PHASE_JS)
        write(os.path.join(d, 'post.js'), PHASE_JS)


USE_ACTIONS = """      - uses: actions/checkout@v4
      - uses: ./.github/actions/pa
      - uses: ./.github/actions/ps
      - uses: ./.github/actions/pf
      - uses: ./.github/actions/pc
"""

# A bash body that records INT/TERM in a file and keeps running for about 2 min.
def trap_loop(tag, n=12):
    return f"""          f="$RUNNER_TEMP/xf_trap_{tag}"
          : > "$f"
          date +%s > "$RUNNER_TEMP/xf_t0_{tag}"
          trap 'echo int >> "$f"' INT
          trap 'echo term >> "$f"' TERM
          trap 'echo hup >> "$f"' HUP
          for i in $(seq {n}); do sleep 10 & wait $!; done
          echo end >> "$f"
"""

# Lines for a later step: trap file, elapsed bucket since t0.
def trap_report(tag):
    return f"""          f="$RUNNER_TEMP/xf_trap_{tag}"
          echo "DIFF::{tag}_trap=$(tr '\\n' ',' < "$f" 2>/dev/null)"
          e=$(( $(date +%s) - $(cat "$RUNNER_TEMP/xf_t0_{tag}") ))
          if [ $e -lt 55 ]; then b=lt55; elif [ $e -lt 64 ]; then b=55to64; elif [ $e -lt 80 ]; then b=64to80; else b=ge80; fi
          echo "DIFF::{tag}_elapsed=$b"
          echo "elapsed_raw=$e"
"""

def posts_report(job):
    return f"""      - name: posts so far
        if: always()
        run: echo "DIFF::posts_before_end=$(cat "$RUNNER_TEMP/xf_posts_{job}" 2>/dev/null | tr '\\n' ',')"
"""

MATRIX = """    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
"""

def status_steps(tag):
    return f"""      - name: default
        id: dflt
        run: echo "DIFF::{tag}_default=ran"
      - name: on failure
        if: failure()
        run: echo "DIFF::{tag}_failure=ran"
      - name: on cancelled
        if: cancelled()
        run: echo "DIFF::{tag}_cancelled=ran"
      - name: not cancelled
        if: '!cancelled()'
        run: echo "DIFF::{tag}_notcancelled=ran"
      - name: success or failure
        if: success() || failure()
        run: echo "DIFF::{tag}_succ_or_fail=ran"
"""


def wf_step():
    return f"""name: xf-step
on: push
defaults:
  run:
    shell: bash
jobs:
  st:
{MATRIX}    timeout-minutes: 6
    steps:
{USE_ACTIONS}      - id: slow
        timeout-minutes: 1
        run: |
{trap_loop('st')}      - id: rep
        if: always()
        run: |
          echo "DIFF::st_outcome=${{{{ steps.slow.outcome }}}}/${{{{ steps.slow.conclusion }}}}"
          echo "DIFF::st_status=${{{{ job.status }}}}"
          echo "DIFF::st_is_cancelled=${{{{ steps.slow.outcome == 'cancelled' }}}}"
{trap_report('st')}{status_steps('st')}  st_coe:
{MATRIX}    timeout-minutes: 6
    steps:
{USE_ACTIONS}      - id: slow
        timeout-minutes: 1
        continue-on-error: true
        shell: pwsh
        run: |
          Get-Date -UFormat %s | Set-Content "$env:RUNNER_TEMP/xf_t0_coe"
          Set-Content "$env:RUNNER_TEMP/xf_trap_coe" ''
          try {{ Start-Sleep -Seconds 120 }} finally {{ Add-Content "$env:RUNNER_TEMP/xf_trap_coe" 'finally' }}
          Add-Content "$env:RUNNER_TEMP/xf_trap_coe" 'end'
      - id: rep
        run: |
          echo "DIFF::coe_outcome=${{{{ steps.slow.outcome }}}}/${{{{ steps.slow.conclusion }}}}"
          echo "DIFF::coe_status=${{{{ job.status }}}}"
          echo "DIFF::coe_trap=$(tr -d '\\r' < "$RUNNER_TEMP/xf_trap_coe" | tr '\\n' ',')"
          t0=$(tr -d '\\r' < "$RUNNER_TEMP/xf_t0_coe"); t0=${{t0%%.*}}
          e=$(( $(date +%s) - t0 ))
          if [ $e -lt 55 ]; then b=lt55; elif [ $e -lt 64 ]; then b=55to64; elif [ $e -lt 80 ]; then b=64to80; else b=ge80; fi
          echo "DIFF::coe_elapsed=$b"
          echo "elapsed_raw=$e"
{status_steps('coe')}  agg:
{MATRIX}    needs: [st, st_coe]
    if: always()
    steps:
      - run: |
          echo "DIFF::agg_st=${{{{ needs.st.result }}}}"
          echo "DIFF::agg_coe=${{{{ needs.st_coe.result }}}}"
"""


def wf_job():
    return f"""name: xf-job
on: push
defaults:
  run:
    shell: bash
jobs:
  jt:
{MATRIX}    timeout-minutes: 1
    steps:
{USE_ACTIONS}      - id: slow
        run: |
{trap_loop('jt')}{status_steps('jt')}      - id: rep
        if: always()
        run: |
          echo "DIFF::jt_outcome=${{{{ steps.slow.outcome }}}}/${{{{ steps.slow.conclusion }}}}"
          echo "DIFF::jt_status=${{{{ job.status }}}}"
          echo "DIFF::jt_is_cancelled=${{{{ steps.slow.outcome == 'cancelled' }}}}"
          echo "DIFF::jt_is_success=${{{{ steps.slow.outcome == 'success' }}}}"
          echo "DIFF::jt_default_step=${{{{ steps.dflt.outcome }}}}"
{trap_report('jt')}      - id: rep2
        if: always()
        run: echo "DIFF::jt_rep_outcome=${{{{ steps.rep.outcome }}}}"
{posts_report('jt')}  jt_agg:
{MATRIX}    needs: jt
    if: always()
    steps:
      - run: |
          echo "DIFF::agg_jt=${{{{ needs.jt.result }}}}"
          echo "DIFF::agg_has_cancelled=${{{{ contains(needs.*.result, 'cancelled') }}}}"
  jt_dep:
    needs: jt
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::jt_dep=ran"
  jt_onfail:
    needs: jt
    if: failure()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::jt_onfail=ran"
  jt_oncancel:
    needs: jt
    if: cancelled()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::jt_oncancel=ran"
"""


def wf_job_fail_then():
    """Order of conclusions: a step fails, then the job timeout fires in an always() step; and reverse."""
    return f"""name: xf-order
on: push
defaults:
  run:
    shell: bash
jobs:
  fail_then_to:
{MATRIX}    timeout-minutes: 1
    steps:
      - run: exit 3
      - id: cleanup
        if: always()
        run: |
{trap_loop('ft')}      - id: rep
        if: always()
        run: |
          echo "DIFF::ft_cleanup=${{{{ steps.cleanup.outcome }}}}/${{{{ steps.cleanup.conclusion }}}}"
          echo "DIFF::ft_status=${{{{ job.status }}}}"
{trap_report('ft')}  to_then_fail:
{MATRIX}    timeout-minutes: 1
    steps:
      - run: sleep 100
      - id: bad
        if: always()
        run: exit 4
      - id: rep
        if: always()
        run: |
          echo "DIFF::tf_bad=${{{{ steps.bad.outcome }}}}"
          echo "DIFF::tf_status=${{{{ job.status }}}}"
  long_cleanup:
{MATRIX}    timeout-minutes: 1
    steps:
      - run: sleep 100
      - id: lc
        if: always()
        run: |
          date +%s > "$RUNNER_TEMP/xf_t0_lc"
          sleep 30
          echo "DIFF::lc_done=1"
      - if: always()
        run: |
          echo "DIFF::lc_outcome=${{{{ steps.lc.outcome }}}}"
          e=$(( $(date +%s) - $(cat "$RUNNER_TEMP/xf_t0_lc") ))
          echo "elapsed_raw=$e"
          [ $e -ge 28 ] && echo "DIFF::lc_full=1" || echo "DIFF::lc_full=0"
  agg:
{MATRIX}    needs: [fail_then_to, to_then_fail, long_cleanup]
    if: always()
    steps:
      - run: |
          echo "DIFF::r_ft=${{{{ needs.fail_then_to.result }}}}"
          echo "DIFF::r_tf=${{{{ needs.to_then_fail.result }}}}"
          echo "DIFF::r_lc=${{{{ needs.long_cleanup.result }}}}"
"""


def ff_job(os_label, short):
    return f"""  ff{short}:
    runs-on: {os_label}
    timeout-minutes: 6
    strategy:
      matrix:
        k: [fail, slow]
    steps:
{USE_ACTIONS}      - id: s
        run: |
          if [ "${{{{ matrix.k }}}}" = fail ]; then sleep 45; echo "DIFF::ff_failed=1"; exit 1; fi
{trap_loop('ff')}{status_steps('ff')}      - id: rep
        if: always()
        run: |
          echo "DIFF::ff_outcome=${{{{ steps.s.outcome }}}}/${{{{ steps.s.conclusion }}}}"
          echo "DIFF::ff_status=${{{{ job.status }}}}"
          if [ "${{{{ matrix.k }}}}" = slow ]; then
          echo "DIFF::ff_trap=$(tr '\\n' ',' < "$RUNNER_TEMP/xf_trap_ff" 2>/dev/null)"
          fi
{posts_report('ff' + short)}  ff{short}_agg:
    needs: ff{short}
    if: always()
    runs-on: {os_label}
    steps:
      - run: echo "DIFF::agg_ff=${{{{ needs.ff{short}.result }}}}"
"""


def wf_ff():
    return "name: xf-ff\non: push\ndefaults:\n  run:\n    shell: bash\njobs:\n" + ff_job('ubuntu-latest', 'l') + ff_job('windows-latest', 'w')


COMP = """name: slowcomp
description: composite with a slow inner step
inputs:
  tag: {description: tag, required: true}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::${{ inputs.tag }}_c1=ran"
    - id: cslow
      shell: bash
      run: |
        f="$RUNNER_TEMP/xf_trap_${{ inputs.tag }}"
        : > "$f"
        trap 'echo int >> "$f"' INT
        trap 'echo term >> "$f"' TERM
        for i in $(seq 12); do sleep 10 & wait $!; done
        echo end >> "$f"
    - shell: bash
      run: echo "DIFF::${{ inputs.tag }}_c_default=ran"
    - if: always()
      shell: bash
      run: |
        echo "DIFF::${{ inputs.tag }}_c_always=${{ steps.cslow.outcome }}/${{ steps.cslow.conclusion }}"
        echo "DIFF::${{ inputs.tag }}_c_jobstatus=${{ job.status }}"
    - if: failure()
      shell: bash
      run: echo "DIFF::${{ inputs.tag }}_c_failure=ran"
    - if: cancelled()
      shell: bash
      run: echo "DIFF::${{ inputs.tag }}_c_cancelled=ran"
"""


def wf_comp():
    return f"""name: xf-comp
on: push
defaults:
  run:
    shell: bash
jobs:
  cst:
{MATRIX}    timeout-minutes: 6
    steps:
      - uses: actions/checkout@v4
      - id: c
        timeout-minutes: 1
        uses: ./.github/actions/slowcomp
        with:
          tag: cst
      - id: rep
        if: always()
        run: |
          echo "DIFF::cst_outcome=${{{{ steps.c.outcome }}}}/${{{{ steps.c.conclusion }}}}"
          echo "DIFF::cst_status=${{{{ job.status }}}}"
          echo "DIFF::cst_trap=$(tr '\\n' ',' < "$RUNNER_TEMP/xf_trap_cst" 2>/dev/null)"
  cjt:
{MATRIX}    timeout-minutes: 1
    steps:
      - uses: actions/checkout@v4
      - id: c
        uses: ./.github/actions/slowcomp
        with:
          tag: cjt
      - id: rep
        if: always()
        run: |
          echo "DIFF::cjt_outcome=${{{{ steps.c.outcome }}}}/${{{{ steps.c.conclusion }}}}"
          echo "DIFF::cjt_status=${{{{ job.status }}}}"
          echo "DIFF::cjt_trap=$(tr '\\n' ',' < "$RUNNER_TEMP/xf_trap_cjt" 2>/dev/null)"
  agg:
{MATRIX}    needs: [cst, cjt]
    if: always()
    steps:
      - run: |
          echo "DIFF::r_cst=${{{{ needs.cst.result }}}}"
          echo "DIFF::r_cjt=${{{{ needs.cjt.result }}}}"
"""


CALLED = """name: xf-called
on:
  workflow_call:
    inputs:
      os: {type: string, required: true}
    outputs:
      o:
        value: ${{ jobs.inner.outputs.o }}
defaults:
  run:
    shell: bash
jobs:
  inner:
    runs-on: ${{ inputs.os }}
    timeout-minutes: 1
    outputs:
      o: ${{ steps.a.outputs.o }}
    steps:
      - id: a
        run: echo "o=set" >> "$GITHUB_OUTPUT"
      - id: slow
        run: for i in $(seq 12); do sleep 10 & wait $!; done
      - if: always()
        run: |
          echo "DIFF::inner_status=${{ job.status }}"
          echo "DIFF::inner_slow=${{ steps.slow.outcome }}"
  inner_step:
    runs-on: ${{ inputs.os }}
    steps:
      - id: slow
        timeout-minutes: 1
        continue-on-error: true
        run: for i in $(seq 12); do sleep 10 & wait $!; done
      - run: echo "DIFF::inner_step_slow=${{ steps.slow.outcome }}/${{ steps.slow.conclusion }}"
"""


def wf_reuse():
    s = "name: xf-reuse\non: push\ndefaults:\n  run:\n    shell: bash\njobs:\n"
    for short, osl in (('l', 'ubuntu-latest'), ('w', 'windows-latest')):
        s += f"""  call{short}:
    uses: ./.github/workflows/xf-called.yml
    with:
      os: {osl}
  after{short}:
    needs: call{short}
    if: always()
    runs-on: {osl}
    steps:
      - run: |
          echo "DIFF::after_result=${{{{ needs.call{short}.result }}}}"
          echo "DIFF::after_o=${{{{ needs.call{short}.outputs.o }}}}"
"""
    return s


# Process checks: pwsh, with a positive control (a process known to be alive).
def alive_pwsh(pairs):
    lines = ["          function Alive($n) {",
             "            if ($IsLinux) { $out = & pgrep -f \"(sleep|Start-Sleep -Seconds) $n\"; return [int][bool]$out }",
             "            $p = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match \"(sleep(\\.exe)?`\"?\\s+$n)|(Start-Sleep -Seconds $n)\" }",
             "            return [int][bool]$p",
             "          }"]
    for key, n in pairs:
        lines.append(f"          Write-Output \"DIFF::{key}=$(Alive {n})\"")
    lines.append("          $global:LASTEXITCODE = 0")
    return "\n".join(lines) + "\n"


def wf_proc():
    return f"""name: xf-proc
on: push
defaults:
  run:
    shell: bash
jobs:
  pt:
{MATRIX}    timeout-minutes: 6
    steps:
      - name: start background processes
        run: |
          date +%s > "$RUNNER_TEMP/xf_t0_bg"
          nohup sleep 291 > /dev/null 2>&1 &
          ( trap '' TERM INT HUP; exec sleep 292 ) > /dev/null 2>&1 &
          sleep 25 &
          echo started
      - name: bg step length
        run: |
          e=$(( $(date +%s) - $(cat "$RUNNER_TEMP/xf_t0_bg") ))
          echo "elapsed_raw=$e"
          [ $e -lt 20 ] && echo "DIFF::bg_step_quick=1" || echo "DIFF::bg_step_quick=0"
      - name: start-process (pwsh)
        shell: pwsh
        run: |
          Start-Process -FilePath pwsh -ArgumentList '-NoProfile','-Command','Start-Sleep -Seconds 293'
          Start-Sleep -Seconds 3
      - name: control
        shell: pwsh
        run: |
          $ctl = Start-Process -FilePath pwsh -ArgumentList '-NoProfile','-Command','Start-Sleep -Seconds 299' -PassThru
          Start-Sleep -Seconds 3
{alive_pwsh([('ctl_alive', 299), ('bg_nohup', 291), ('bg_ignore', 292), ('bg_startproc', 293)])}          Stop-Process -Id $ctl.Id -Force
      - id: slow
        timeout-minutes: 1
        continue-on-error: true
        run: |
          ( trap '' TERM INT HUP; exec sleep 294 ) > /dev/null 2>&1 &
          trap '' TERM INT HUP
          sleep 100
      - name: after timeout
        if: always()
        shell: pwsh
        run: |
{alive_pwsh([('after_bg_nohup', 291), ('after_bg_ignore', 292), ('after_bg_startproc', 293)])}          Write-Output "DIFF::slow=${{{{ steps.slow.outcome }}}}/${{{{ steps.slow.conclusion }}}}"
  pt_after:
{MATRIX}    needs: pt
    if: always()
    steps:
      - name: leftovers of pt
        shell: pwsh
        run: |
          $ctl = Start-Process -FilePath pwsh -ArgumentList '-NoProfile','-Command','Start-Sleep -Seconds 298' -PassThru
          Start-Sleep -Seconds 3
{alive_pwsh([('next_ctl', 298), ('next_nohup', 291), ('next_ignore', 292), ('next_startproc', 293), ('next_slowchild', 294)])}          Stop-Process -Id $ctl.Id -Force
"""


def wf_jobproc():
    """Job timeout and fail-fast: are leftovers of a cancelled leg killed at leg end?"""
    return f"""name: xf-jobproc
on: push
defaults:
  run:
    shell: bash
jobs:
  jp:
{MATRIX}    timeout-minutes: 1
    steps:
      - run: |
          nohup sleep 281 > /dev/null 2>&1 &
          ( trap '' TERM INT HUP; exec sleep 282 ) > /dev/null 2>&1 &
      - shell: pwsh
        run: Start-Process -FilePath pwsh -ArgumentList '-NoProfile','-Command','Start-Sleep -Seconds 283'
      - run: |
          ( trap '' TERM INT HUP; exec sleep 284 ) > /dev/null 2>&1 &
          trap '' TERM INT HUP
          sleep 100
      - name: in cleanup
        if: always()
        shell: pwsh
        run: |
{alive_pwsh([('cl_nohup', 281), ('cl_ignore', 282), ('cl_startproc', 283), ('cl_slowchild', 284)])}
  jp_after:
{MATRIX}    needs: jp
    if: always()
    steps:
      - shell: pwsh
        run: |
          $ctl = Start-Process -FilePath pwsh -ArgumentList '-NoProfile','-Command','Start-Sleep -Seconds 288' -PassThru
          Start-Sleep -Seconds 3
{alive_pwsh([('next_ctl', 288), ('next_nohup', 281), ('next_ignore', 282), ('next_startproc', 283), ('next_slowchild', 284)])}          Stop-Process -Id $ctl.Id -Force
          Write-Output "DIFF::jp_result=${{{{ needs.jp.result }}}}"
"""


BUCKET = """          if [ $e -lt 64 ]; then b=lt64; elif [ $e -lt 72 ]; then b=64to72; elif [ $e -lt 80 ]; then b=72to80; else b=ge80; fi
"""


def wf_min_signal():
    return f"""name: xf-min-cancel-signal
on: push
defaults:
  run:
    shell: bash
jobs:
  sig:
{MATRIX}    steps:
      - id: trap
        timeout-minutes: 1
        continue-on-error: true
        run: |
          f="$RUNNER_TEMP/sig_trap"; : > "$f"; date +%s > "$RUNNER_TEMP/t_trap"
          trap 'echo int >> "$f"' INT
          trap 'echo term >> "$f"' TERM
          for i in $(seq 12); do sleep 10 & wait $!; done
          echo end >> "$f"
      - id: fin
        timeout-minutes: 1
        continue-on-error: true
        shell: pwsh
        run: |
          Set-Content "$env:RUNNER_TEMP/sig_fin" ''
          try {{ Start-Sleep -Seconds 120 }} finally {{ Add-Content "$env:RUNNER_TEMP/sig_fin" 'finally' }}
      - id: deaf
        timeout-minutes: 1
        continue-on-error: true
        run: |
          date +%s > "$RUNNER_TEMP/t_deaf"
          trap '' INT TERM
          sleep 100
      - if: always()
        run: |
          now=$(date +%s)
          e=$(( now - $(cat "$RUNNER_TEMP/t_deaf") )); echo "deaf_raw=$e"
{BUCKET}          echo "DIFF::deaf_elapsed=$b"
          echo "DIFF::trap=$(tr '\\n' ',' < "$RUNNER_TEMP/sig_trap")"
          echo "DIFF::finally=$(tr -d '\\r' < "$RUNNER_TEMP/sig_fin" | tr '\\n' ',')"
          echo "DIFF::outcomes=${{{{ steps.trap.outcome }}}}/${{{{ steps.fin.outcome }}}}/${{{{ steps.deaf.outcome }}}}"
"""


def wf_min_always():
    ff = ''
    for short, osl in (('l', 'ubuntu-latest'), ('w', 'windows-latest')):
        ff += f"""  ff{short}:
    runs-on: {osl}
    strategy:
      matrix:
        k: [fail, slow]
    steps:
      - if: matrix.k == 'fail'
        run: sleep 20; exit 1
      - id: cl
        if: always() && matrix.k == 'slow'
        run: |
          sleep 60
          echo end > "$RUNNER_TEMP/ff_cl"
      - if: always() && matrix.k == 'slow'
        run: |
          echo "DIFF::ff_cl=${{{{ steps.cl.outcome }}}}/${{{{ steps.cl.conclusion }}}}"
          echo "DIFF::ff_cl_file=$(cat "$RUNNER_TEMP/ff_cl" 2>/dev/null)"
"""
    return f"""name: xf-min-always-running
on: push
defaults:
  run:
    shell: bash
jobs:
  jt:
{MATRIX}    timeout-minutes: 1
    steps:
      - id: cl
        if: always()
        run: |
          sleep 80
          echo end > "$RUNNER_TEMP/jt_cl"
      - if: always()
        run: |
          echo "DIFF::jt_cl=${{{{ steps.cl.outcome }}}}/${{{{ steps.cl.conclusion }}}}"
          echo "DIFF::jt_cl_file=$(cat "$RUNNER_TEMP/jt_cl" 2>/dev/null)"
          echo "DIFF::jt_status=${{{{ job.status }}}}"
{ff}"""


MIN_COMP = """name: jscomp
description: composite with a slow inner step and an always() step
runs:
  using: composite
  steps:
    - shell: bash
      run: sleep 90
    - if: always()
      shell: bash
      run: echo "DIFF::inner_job_status=${{ job.status }}"
"""


def wf_min_comp():
    return f"""name: xf-min-comp-jobstatus
on: push
jobs:
  cjt:
{MATRIX}    timeout-minutes: 1
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/jscomp
      - if: always()
        shell: bash
        run: echo "DIFF::outer_job_status=${{{{ job.status }}}}"
"""


TM_COMP = """name: tmcomp
description: composite step with its own timeout-minutes
runs:
  using: composite
  steps:
    - shell: bash
      run: date +%s > "$RUNNER_TEMP/tm_t0"
    - id: s
      shell: bash
      timeout-minutes: 1
      continue-on-error: true
      run: sleep 90
    - if: always()
      shell: bash
      run: echo "DIFF::inner_s=${{ steps.s.outcome }}/${{ steps.s.conclusion }}"
"""


def wf_comp_tm():
    return f"""name: xf-comp-tm
on: push
jobs:
  tm:
{MATRIX}    timeout-minutes: 4
    steps:
      - uses: actions/checkout@v4
      - id: c
        continue-on-error: true
        uses: ./.github/actions/tmcomp
      - if: always()
        shell: bash
        run: |
          e=$(( $(date +%s) - $(cat "$RUNNER_TEMP/tm_t0" 2>/dev/null || date +%s) )); echo "raw=$e"
          if [ $e -lt 75 ]; then b=lt75; else b=ge75; fi
          echo "DIFF::tm_elapsed=$b"
          echo "DIFF::tm_c=${{{{ steps.c.outcome }}}}/${{{{ steps.c.conclusion }}}}"
"""


FIXTURES = {
    'xf-comp-tm': {'tm.yml': wf_comp_tm},
    'xf-min-cancel-signal': {'sig.yml': wf_min_signal},
    'xf-min-always-running': {'run.yml': wf_min_always},
    'xf-min-comp-jobstatus': {'comp.yml': wf_min_comp},
    'xf-step': {'xf-step.yml': wf_step},
    'xf-job': {'xf-job.yml': wf_job},
    'xf-order': {'xf-order.yml': wf_job_fail_then},
    'xf-ff': {'xf-ff.yml': wf_ff},
    'xf-comp': {'xf-comp.yml': wf_comp},
    'xf-reuse': {'xf-reuse.yml': wf_reuse, 'xf-called.yml': lambda: CALLED},
    'xf-proc': {'xf-proc.yml': wf_proc},
    'xf-jobproc': {'xf-jobproc.yml': wf_jobproc},
}
NEEDS_ACTIONS = {'xf-step', 'xf-job', 'xf-ff'}
LCI_YML = {'xf-ff': 'parallel: 3\n', 'xf-min-always-running': 'parallel: 3\n', 'xf-order': 'parallel: 3\n', 'xf-reuse': 'parallel: 3\n'}

for name in sys.argv[1:] or FIXTURES:
    fx = os.path.join(ROOT, name)
    for fn, gen in FIXTURES[name].items():
        write(os.path.join(fx, '.github', 'workflows', fn), gen())
    if name in NEEDS_ACTIONS:
        actions(fx)
    if name == 'xf-comp':
        write(os.path.join(fx, '.github', 'actions', 'slowcomp', 'action.yml'), COMP)
    if name == 'xf-comp-tm':
        write(os.path.join(fx, '.github', 'actions', 'tmcomp', 'action.yml'), TM_COMP)
    if name == 'xf-min-comp-jobstatus':
        write(os.path.join(fx, '.github', 'actions', 'jscomp', 'action.yml'), MIN_COMP)
    if name in LCI_YML:
        write(os.path.join(fx, '.lci.yml'), LCI_YML[name])
    write(os.path.join(fx, 'README.md'), f'# {name}\n\nTimeout and cancellation probe (xf). Generated by findings/xf_gen.py.\n')
    write(os.path.join(fx, 'difftest.json'), json.dumps({}) + '\n')
    print('wrote', name)
