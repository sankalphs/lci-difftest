"""XJ minimal fixtures (one per mismatch class). python findings/xj_min.py"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xj_gen import ROOT, pystep, reader, workflow, job, wstdout, wout, U  # noqa: E402

MIN = {}

# 1. stop-commands state does not carry into the next step on GitHub
MIN['stop-steps'] = workflow('xj-min-stop-steps', [job('stop', [
    pystep('t1', wstdout(b'::stop-commands::xjtok99\n')),
    pystep('t2', wstdout(b'::set-output name=a::1\n')),
    pystep('t3', wstdout(b'::stop-commands::xj tok98\n')),
    pystep('t4', wstdout(b'::set-output name=b::2\n')),
    reader({'XJT_T2': '${{ toJSON(steps.t2.outputs) }}', 'XJT_T4': '${{ toJSON(steps.t4.outputs) }}'})])])

# 2. a lone CR ends a line for workflow commands
MIN['cr'] = workflow('xj-min-cr', [job('cr', [
    pystep('c1', wstdout(b'::set-output name=a::x\ry\n')),
    pystep('c2', wstdout(b'progress 50%\r::set-output name=b::v\n')),
    pystep('c3', wstdout(b'::add-mask::xjcra\rxjcrb\nDIFF::cr_masked=xjcrb\n')),
    pystep('c4', wstdout(b'::warning::xjcr-ann\rtail\n')),
    reader({'XJT_C1': '${{ toJSON(steps.c1.outputs) }}', 'XJT_C2': '${{ toJSON(steps.c2.outputs) }}'})])])

# 3. k==v in command properties
MIN['propeq'] = workflow('xj-min-propeq', [job('propeq', [
    '      - uses: actions/checkout@v4',
    pystep('p1', wstdout(b'::set-output name==x::v\n')),
    pystep('p2', wstdout(b'::error title==T1::xj-propeq\n::warning file==src/a.txt,line=2::xj-propeq2\n')),
    reader({'XJT_P1': '${{ toJSON(steps.p1.outputs) }}'})])])

# 4. Unicode case folding (Go EqualFold/ToLower vs .NET OrdinalIgnoreCase)
MIN['fold'] = workflow('xj-min-fold', [job('fold', [
    pystep('o1', wout(U('k=1\nK=2\n'))),
    pystep('o2', wout(U('ß=1\nẞ=2\n'))),
    pystep('o3', wout(U('k=1\n'))),
    pystep('s1', wstdout(U('::stop-commands::Ktok79\n::ktok79::\n::set-output name=b::2\n::Ktok79::\n'))),
    pystep('m1', wstdout(U('::add-masK::xjkelvin8\nDIFF::kelvin_mask=xjkelvin8\n::NOTİCE::xj-fold-notice\n'))),
    reader({'XJT_O1': '${{ toJSON(steps.o1.outputs) }}', 'XJT_O2': '${{ toJSON(steps.o2.outputs) }}',
            'XJS_O3K': "${{ steps.o3.outputs['K'] }}", 'XJT_S1': '${{ toJSON(steps.s1.outputs) }}'})])])

# 5. adjacent mask matches merge into one ***
MIN['maskadj'] = workflow('xj-min-maskadj', [job('maskadj', [
    pystep('m', wstdout(b'::add-mask::xjAdj1\n::add-mask::xjQb2\nDIFF::adj=xjAdj1xjAdj1\nDIFF::touch=xjAdj1xjQb2\nDIFF::sep=xjAdj1 xjAdj1\n'))])])

# 6. ::set-output longer than 1 MiB
MIN['bigcmd'] = workflow('xj-min-bigcmd', [job('bigcmd', [
    pystep('b1', "import sys\nsys.stdout.buffer.write(b'::set-output name=v::' + b'x' * (1024 * 1024 + 16) + b'XJEND\\n')\n"),
    reader({'XJR_B1END': "${{ endsWith(steps.b1.outputs.v, 'XJEND') }}", 'XJR_B1OC': '${{ steps.b1.outcome }}'})])])

# 7. a child that writes after the step's process exits
MIN['late'] = workflow('xj-min-late', [job('late', [
    pystep('lt', "import subprocess, sys\nsubprocess.Popen([sys.executable, '-c', \"import time, sys; time.sleep(3); "
           "sys.stdout.write('::set-output name=late::v\\\\nDIFF::late_child=printed\\\\n'); sys.stdout.flush()\"])\n"
           "print('DIFF::late_parent=exit', flush=True)\n"),
    pystep(None, 'import time\ntime.sleep(6)\n', coe=False, name='wait'),
    reader({'XJT_LT': '${{ toJSON(steps.lt.outputs) }}'})])])

def late_step(sid, delay):
    return pystep(sid, "import subprocess, sys, time\nt0 = time.time()\nsubprocess.Popen([sys.executable, '-c', \"import time, sys; time.sleep(%d); "
                  "sys.stdout.write('::set-output name=late::v\\\\nDIFF::late%d_child=printed\\\\n'); sys.stdout.flush()\"])\n"
                  "print('DIFF::late%d_parent=exit', flush=True)\n" % (delay, delay, delay))


MIN['late2'] = workflow('xj-min-late2', [job('late2', [
    pystep('t0', "import time, os\nopen(os.path.join(os.environ['RUNNER_TEMP'], 't0'), 'w').write(str(time.time()))\n", coe=False),
    late_step('l10', 10),
    pystep('t1', "import time, os\nd = time.time() - float(open(os.path.join(os.environ['RUNNER_TEMP'], 't0')).read())\n"
           "print('DIFF::l10_step_waited_9s=%s' % (d > 9), flush=True)\nopen(os.path.join(os.environ['RUNNER_TEMP'], 't0'), 'w').write(str(time.time()))\n", coe=False),
    late_step('l40', 40),
    pystep('t2', "import time, os\nd = time.time() - float(open(os.path.join(os.environ['RUNNER_TEMP'], 't0')).read())\n"
           "print('DIFF::l40_step_waited_39s=%s' % (d > 39), flush=True)\ntime.sleep(45)\n", coe=False),
    reader({'XJT_L10': '${{ toJSON(steps.l10.outputs) }}', 'XJT_L40': '${{ toJSON(steps.l40.outputs) }}'})])])

MIN['late3'] = workflow('xj-min-late3', [job('late3', [late_step('d%d' % d, d) for d in (4, 5, 6, 7, 8, 9)] + [
    pystep(None, 'import time\ntime.sleep(12)\n', coe=False, name='wait'),
    reader({'XJT_D%d' % d: '${{ toJSON(steps.d%d.outputs) }}' % d for d in (4, 5, 6, 7, 8, 9)})])])

# 8. ::echo:: with a bad value
MIN['echo2'] = workflow('xj-min-echo2', [job('echo', [
    pystep('e1', wstdout(b'::echo::bogus\n::set-output name=a::1\n')),
    pystep('e2', wstdout(b'::echo::ON\n::set-output name=a::1\n::echo::off\n')),
    reader({'XJR_E1OC': '${{ steps.e1.outcome }}', 'XJR_E2OC': '${{ steps.e2.outcome }}', 'XJT_E1': '${{ toJSON(steps.e1.outputs) }}'})])])

# 9. object / array job output
MIN['jobobj'] = workflow('xj-min-jobobj', [
    job('src', [pystep('ok', wout(b'v=ok\n'), coe=False)],
        extra="    outputs:\n      obj: ${{ steps.ok.outputs }}\n      s: fine"),
    job('use', [reader({'XJT_OBJ': '${{ toJSON(needs.src.outputs) }}', 'XJR_RES': '${{ needs.src.result }}'})],
        extra='    needs: src\n    if: always()')])

# 10. GITHUB_STEP_SUMMARY replaced by a directory
MIN['sumdir'] = workflow('xj-min-sumdir', [job('sumdir', [
    pystep('u1', "import os\np = os.environ['GITHUB_STEP_SUMMARY']\nos.remove(p)\nos.mkdir(p)\n"),
    reader({'XJR_U1': '${{ steps.u1.outcome }}'})])])

# 11. annotation line numbers over int32
MIN['annline'] = workflow('xj-min-annline', [job('annline', [
    '      - uses: actions/checkout@v4',
    pystep(None, wstdout(b'::error file=src/a.txt,line=2147483648::xj-big-line\n::error file=src/a.txt,line=2147483647::xj-max-line\n'), coe=False, name='ann'),
    pystep(None, "print('DIFF::annline=done')\n", coe=False, name='done')])])


def main():
    for name, text in MIN.items():
        d = os.path.join(ROOT, 'fixtures', 'xj-min-' + name)
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(os.path.join(d, '.github', 'workflows'))
        os.makedirs(os.path.join(d, 'src'))
        open(os.path.join(d, 'src', 'a.txt'), 'w', newline='\n').write('line1\nline2\nline3\n')
        open(os.path.join(d, '.github', 'workflows', 'ci.yml'), 'w', encoding='utf-8', newline='\n').write(text)
    print(' '.join('xj-min-' + n for n in MIN))


if __name__ == '__main__':
    main()
