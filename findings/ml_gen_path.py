#!/usr/bin/env python3
"""Fixture ml-path1: host paths in contexts, env, inputs, conditions and annotations, in a job container, on the host and in docker steps."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import st, job, co
CX = {'ws': 'github.workspace', 'temp': 'runner.temp', 'tc': 'runner.tool_cache', 'rws': 'runner.workspace', 'ev': 'github.event_path', 'ap': 'github.action_path', 'ewsp': 'env.GITHUB_WORKSPACE', 'etmp': 'env.RUNNER_TEMP', 'ejob': 'env.JW',
      'out': 'steps.o.outputs.p', 'outh': 'steps.oh.outputs.p', 'jc': "job.container.network && 'net'", 'js': 'steps.js.outputs.p', 'jsi': 'steps.js.outputs.i', 'gh': 'fromJSON(toJSON(github)).workspace', 'fmt': "format('{0}/x', github.workspace)", 'ghenv': 'github.env', 'ghout': 'github.output', 'ghpath': 'github.path', 'ghsum': 'github.step_summary'}
FORMS = {'plain': '${{ github.workspace }}', 'sub': '${{ github.workspace }}/a b', 'pre': 'x${{ github.workspace }}', 'opt': '--dir=${{ github.workspace }}/d', 'colon': '/x:${{ github.workspace }}/d', 'nl': '${{ github.workspace }}/a\n${{ github.workspace }}/b', 'q': '"${{ github.workspace }}"', 'sib': '${{ github.workspace }}x',
         'comma': '${{ github.workspace }}/a,${{ github.workspace }}/b', 'dots': '${{ github.workspace }}/../x', 'slash': '${{ github.workspace }}/', 'dbl': '${{ github.workspace }}//a', 'temp': '${{ runner.temp }}/t', 'tc': '${{ runner.tool_cache }}/node', 'rws': '${{ runner.workspace }}/z', 'ev': '${{ github.event_path }}', 'home': '/home/runner/x', 'url': 'file://${{ github.workspace }}/f', 'json': '{"d":"${{ github.workspace }}"}', 'lead': ' ${{ github.workspace }}', 'cmdf': '${{ github.output }}', 'act': '${{ github.action_path }}/f'}
pr = "import json,os;print('DIFF::%s='+json.dumps({k[2:]:v for k,v in sorted(os.environ.items()) if k.startswith('%s')},ensure_ascii=False))"
RUN = '\n'.join('echo \'DIFF::t_%s=[${{ %s }}]\'' % (k, v) for k, v in CX.items())
JS = r'''
const fs=require('fs');const e=process.env;
const p=(k,o)=>fs.appendFileSync(1,'DIFF::'+k+'='+JSON.stringify(o)+'\n');
const pick=(pre)=>Object.fromEntries(Object.entries(e).filter(([k])=>k.startsWith(pre)).sort().map(([k,v])=>[k.slice(pre.length),v]));
const T=e.INPUT_TAG+(e.STATE_x?'post':'');
p(T+'_in',pick('INPUT_'));p(T+'_e',pick('F_'));
p(T+'_g',Object.fromEntries(['GITHUB_WORKSPACE','RUNNER_TEMP','RUNNER_TOOL_CACHE','RUNNER_WORKSPACE','GITHUB_EVENT_PATH','GITHUB_ACTION_PATH','HOME'].map(k=>[k,e[k]])));
p(T+'_cwd',process.cwd());p(T+'_argv',process.argv.slice(1));
if(!e.STATE_x){fs.appendFileSync(e.GITHUB_OUTPUT,'p='+e.GITHUB_WORKSPACE+'/js\ni='+e.INPUT_PLAIN+'\n');fs.appendFileSync(e.GITHUB_STATE,'x='+e.GITHUB_WORKSPACE+'\n');}
else p(T+'_state',e.STATE_x);
'''
F = {'js/action.yml': json.dumps({'name': 'js', 'description': 'd', 'inputs': dict({k: {'description': 'd'} for k in FORMS}, tag={'description': 'd'}, dflt={'description': 'd', 'default': '${{ github.workspace }}/dflt'}, dflt2={'description': 'd', 'default': 'a:${{ runner.temp }}'}), 'runs': {'using': 'node24', 'main': 'm.js', 'post': 'm.js'}, 'outputs': {'p': {'description': 'd'}, 'i': {'description': 'd'}}}),
     'js/m.js': JS, 'src/a.txt': 'a\n', 'src/b.txt': 'b\n', 'm.json': json.dumps({'problemMatcher': [{'owner': 'ml', 'pattern': [{'regexp': '^(E|W) (\\S+):(\\d+): (.*)$', 'severity': 1, 'file': 2, 'line': 3, 'message': 4}]}]})}
F['dk/action.yml'] = json.dumps({'name': 'dk', 'description': 'd', 'inputs': dict({k: {'description': 'd'} for k in FORMS}, tag={'description': 'd'}), 'runs': {'using': 'docker', 'image': 'docker://python:3.12-alpine', 'entrypoint': 'python3', 'args': ['/github/workspace/dk/s.py', '${{ inputs.tag }}'] + ['${{ inputs.%s }}' % k for k in FORMS], 'env': {'R_ws': '${{ github.workspace }}/r', 'R_t': '${{ runner.temp }}/r'}}})
F['dk/s.py'] = '''import json, os, sys
T = sys.argv[1]; e = os.environ
P = lambda k, o: print("DIFF::%s_%s=%s" % (T, k, json.dumps(o, ensure_ascii=False)))
P("args", sys.argv[2:]); P("in", {k[6:]: v for k, v in sorted(e.items()) if k.startswith("INPUT_")}); P("e", {k: v for k, v in sorted(e.items()) if k[:2] in ("F_", "R_", "JW")})
P("g", {k: e.get(k) for k in ("GITHUB_WORKSPACE", "RUNNER_TEMP", "RUNNER_TOOL_CACHE", "RUNNER_WORKSPACE", "GITHUB_EVENT_PATH", "GITHUB_ACTION_PATH", "HOME", "GITHUB_OUTPUT")})
P("ls", sorted(os.listdir("/github")))
'''
comp = [{'shell': 'sh', 'env': {'F_' + k: '${{ inputs.%s }}' % k for k in FORMS}, 'run': RUN.replace('DIFF::t_', 'DIFF::c_') + '\n' + '\n'.join("echo 'DIFF::ci_%s=[${{ inputs.%s }}]'" % (k, k) for k in FORMS if k != 'nl') + '\nenv | grep ^F_ | grep -v F_nl | sort | sed "s/^F_\\([a-z]*\\)=/DIFF::ce_\\1=/"\necho "DIFF::cap=$GITHUB_ACTION_PATH"'},
        {'uses': './js', 'with': {'tag': 'nest', 'plain': '${{ inputs.plain }}', 'act': '${{ github.action_path }}'}}, {'id': 'z', 'shell': 'sh', 'run': 'echo "p=${{ github.action_path }}" >> $GITHUB_OUTPUT'}]
F['comp/action.yml'] = json.dumps({'name': 'c', 'description': 'd', 'inputs': dict({k: {'description': 'd'} for k in FORMS}), 'outputs': {'ap': {'description': 'd', 'value': '${{ github.action_path }}'}, 'zp': {'description': 'd', 'value': '${{ steps.z.outputs.p }}'}}, 'runs': {'using': 'composite', 'steps': comp}}, indent=1)
W = {k: v for k, v in FORMS.items()}
FE = {'F_' + k: v for k, v in FORMS.items()}


def steps(ctr):
    s = [co, {'id': 'o', 'run': 'echo "p=$PWD/o" >> "$GITHUB_OUTPUT"'}, {'id': 'oh', 'run': "echo 'p=${{ github.workspace }}/oh' >> \"$GITHUB_OUTPUT\""},
         st('js', {'uses': './js', 'with': dict(W, tag='js'), 'env': FE}), {'run': RUN},
         {'env': FE, 'run': "env | grep ^F_ | grep -v F_nl | sort | sed 's/^F_\\([a-z]*\\)=/DIFF::e_\\1=/'\necho \"DIFF::e_nl=$(echo \"$F_nl\" | tr '\\n' '|')\"; echo \"DIFF::e_jw=$JW\"; echo \"DIFF::jobenv2=$JX\""},
         st('comp', {'uses': './comp', 'with': W}), {'run': "echo 'DIFF::co=${{ steps.comp.outputs.ap }} ${{ steps.comp.outputs.zp }}'"},
         st('dk', {'uses': './dk', 'with': dict(W, tag='dk'), 'env': FE}),
         {'run': 'echo "G_a=$PWD/ge" >> "$GITHUB_ENV"; echo \'G_b=${{ github.workspace }}/ge\' >> "$GITHUB_ENV"; echo \'G_c=x:${{ github.workspace }}/ge\' >> "$GITHUB_ENV"'},
         {'run': 'echo "DIFF::ge=$G_a $G_b $G_c"; echo \'DIFF::gec=${{ env.G_a }} ${{ env.G_b }} ${{ env.G_c }}\''}]
    conds = {'w': "startsWith(github.workspace, '/__w')", 't': "startsWith(runner.temp, '/__w')", 'o': 'steps.o.outputs.p == format(\'{0}/o\', github.workspace)', 'e': 'env.JW == format(\'{0}/jw\', github.workspace)', 'g': 'env.G_a == env.G_b', 'tc': "startsWith(runner.tool_cache, '/__t')"}
    for k, c in conds.items():
        s.append({'if': c, 'run': 'echo DIFF::if_%s=true' % k})
    pats = {'rel': "'src/*.txt'", 'abs': "format('{0}/src/*.txt', github.workspace)", 'dot': "'./src/*.txt'", 'ctr': "steps.o.outputs.p", 'ctr2': "format('{0}/../src/*.txt', steps.o.outputs.p)", 'env': "format('{0}/src/a.txt', env.WSX)", 'multi': "format('{0}/src/a.txt', github.workspace), format('{0}/src/b.txt', github.workspace)", 'neg': "'src/*.txt', format('!{0}/src/b.txt', github.workspace)", 'tmp': "format('{0}/x.txt', runner.temp)", 'etc': "'/etc/passwd'"}
    s.append({'run': 'echo "WSX=$PWD" >> "$GITHUB_ENV"; echo x > "$RUNNER_TEMP/x.txt"'})
    for k, p in pats.items():
        s.append(st('h_' + k, {'run': 'echo "DIFF::hash_%s=$H"' % k, 'env': {'H': '${{ hashFiles(%s) }}' % p}}))
    s.append({'run': 'echo "::add-matcher::$PWD/m.json"\necho "E $PWD/src/a.txt:3: abs path"\necho "E src/a.txt:4: rel path"\necho \'E ${{ github.workspace }}/src/a.txt:5: context path\'\necho "::error file=$PWD/src/b.txt,line=6::cmd abs"\necho \'::error file=${{ github.workspace }}/src/b.txt,line=7::cmd ctx\'\necho "::error file=./src/b.txt,line=8::cmd dot"\necho "::warning file=/etc/passwd,line=1::outside"\necho "::remove-matcher owner=ml::"'})
    s.append(st('m2', {'run': "echo '::add-matcher::${{ github.workspace }}/m.json'\necho 'E src/a.txt:9: second'"}))
    s.append(st('m3', {'run': "echo '::remove-matcher owner=ml::'; echo '::add-matcher::m.json'\necho 'E src/a.txt:10: third'"}))
    return s


jobs = {}
for n, c in (('ctr', 'debian:12-slim'), ('host', None)):
    jobs[n] = job(c, steps(c), env={'JW': '${{ github.workspace }}/jw', 'JX': 'y ${{ github.workspace }}'})
jobs['sub'] = job('debian:12-slim', [{'uses': 'actions/checkout@v5', 'with': {'path': 'one'}}, {'uses': 'actions/checkout@v5', 'with': {'path': '${{ github.workspace }}/two'}}, st('c3', {'uses': 'actions/checkout@v5', 'with': {'path': '${{ runner.temp }}/three'}}),
                                     {'run': 'ls -d one two three; echo "DIFF::one=$(ls one/src) $(ls two/src)"'}, st('js', {'uses': './one/js', 'with': {'tag': 'sj'}})])
F['.github/workflows/w.yml'] = wf(jobs)
P2 = {k: v for k, v in F.items() if not k.startswith(('.github', 'comp'))}
dk = json.loads(P2['dk/action.yml']); dk['runs']['env'].pop('R_t'); dk['runs']['env']['R_wsl'] = '${{ github.workspace }}/'; P2['dk/action.yml'] = json.dumps(dk)
M = steps(None)
mt = [x for x in M if 'add-matcher' in str(x)]
P2['.github/workflows/w.yml'] = wf({n: job(c, [co, st('dk', {'uses': './dk', 'with': dict(W, tag='dk'), 'env': FE}), st('dd', {'uses': 'docker://python:3.12-alpine', 'with': dict(W, entrypoint='python3', args='/github/workspace/dk/s.py dd'), 'env': FE}),
    {'env': {'O': '${{ github.workspace }}/out/'}, 'run': 'mkdir -p out; echo x > "${O}f.txt"; echo "DIFF::slash=$(ls out 2>&1)"'},
    st('dks', {'uses': 'docker://alpine:3.20', 'env': {'O': '${{ github.workspace }}/out/'}, 'with': {'args': 'sh -c "echo x > ${O}g.txt"'}}), {'run': 'echo "DIFF::slash2=$(ls out)"'}] + mt, env={'JW': '${{ github.workspace }}/jw'}) for n, c in (('ctr', 'debian:12-slim'), ('host', None))})
if __name__ == '__main__':
    write('ml-path1', F)
    write('ml-path2', P2)
