"""PN: seeded whole-workflow fuzz. Complete valid workflows that mix job graph, matrix, reusable calls, step features, local actions and
background steps.   python3 findings/pn_gen.py <fixture> <seed> [nfiles] [only,feature,flags]   writes fixtures/<fixture>
One file w<nn>.yml = one push run. Every job prints ordered DIFF:: lines; findings/pn_cmp.py compares them with GitHub.
Known issues are kept out of the generator: search KNOWN."""
import os, random, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = ['E0', 'E1', 'E2', 'E3']
OUTS = ['v', 'w']


class Str(str):
    pass


def _s(d, v):
    return d.represent_scalar('tag:yaml.org,2002:str', v, style='|' if '\n' in v else None)


yaml.SafeDumper.add_representer(str, _s)
yaml.SafeDumper.ignore_aliases = lambda *a: True


def x(e):
    return '${{ ' + e + ' }}'


class Gen:
    sp = True
    arts = []
    anc = {}

    def __init__(self, seed):
        self.r = random.Random(seed)
        self.files = {}
        self.comps = {}      # name -> dict(outs, inputs)
        self.calls = {}

    def ch(self, *a):
        return self.r.choice(a)

    def p(self, q):
        return self.r.random() < q

    # ---------- values ----------
    def lit(self):
        return self.ch('a', 'b', 'x y', '0', 'true', '', 'A', '1.0', "q'q", '%25', 'é')

    def envval(self, c, level):
        """c: ctx dict. level: wf | job | step"""
        o = [lambda: self.lit()] * 3 + [lambda: x('github.event_name'), lambda: x("github.ref_type == 'branch'")]
        if level != 'wf':
            if c.get('needs'):
                n = self.r.choice(c['needs'])
                o += [lambda: x(f'needs.{n}.result'), lambda: x(f'needs.{n}.outputs.o'), lambda: 'p-' + x(f'needs.{n}.outputs.st')]
            if c.get('mx'):
                k = self.r.choice(c['mx'])
                o += [lambda: x(f'matrix.{k}')] * 2
            if c.get('inputs'):
                i = self.r.choice(c['inputs'])
                o += [lambda: x(f'inputs.{i}')] * 2
            o += [lambda: x('strategy.job-index'), lambda: x("strategy.fail-fast && 'ff' || 'nf'")]
        if level == 'step':
            o += [lambda: x('job.status'), lambda: x('env.' + self.r.choice(E)), lambda: x('env.' + self.r.choice(E) + " || 'dflt'")]
            if c['ids']:
                i = self.r.choice(c['ids'])
                o += [lambda: x(f'steps.{i}.outcome'), lambda: x(f'steps.{i}.outputs.v')] * 2
        return self.r.choice(o)()

    def env(self, c, level, q):
        if not self.p(q):
            return None
        ks = self.r.sample(E, self.r.randint(1, 2))
        return {k: self.envval(c, level) for k in ks}

    # ---------- step conditions ----------
    def stepif(self, c):
        o = ['always()', 'failure()', 'success()', '!cancelled()', 'cancelled()', '!failure()', '!success()', "job.status == 'failure'",
             "job.status == 'success'", "always() && job.status == 'success'", 'true', 'false', "env.E0 == 'a'", "env.E1", "always() && env.E2",
             "github.event_name == 'push'", "failure() || success()", "contains(toJSON(steps), 'failure')", "github.event_name == 'pull_request'",
             "always() && !failure()", "failure() && github.ref_type == 'branch'"]
        if c['ids']:
            i, j = self.r.choice(c['ids']), self.r.choice(c['ids'])
            o += [f"steps.{i}.outcome == 'failure'", f"steps.{i}.conclusion == 'success'", f"always() && steps.{i}.outcome == 'success'",
                  f"always() && steps.{i}.outcome != steps.{i}.conclusion", f"failure() && steps.{i}.conclusion == 'failure'",
                  f"steps.{i}.outputs.v", f"steps.{i}.outputs.v == 'v-{i}'", f"!steps.{i}.outputs.w", f"always() && (steps.{i}.outcome == 'skipped' || steps.{j}.outcome == 'failure')",
                  f"!cancelled() && steps.{j}.outcome == 'skipped'", f"steps.{i}.outcome == 'success' && steps.{j}.outcome == 'success'",
                  f"contains(fromJSON('[\"failure\", \"skipped\"]'), steps.{i}.outcome)", "contains(steps.*.outcome, 'failure') && always()",
                  "contains(steps.*.conclusion, 'failure')", f"steps.nope.outcome == ''"] * 2
        if c.get('bgids'):
            i = self.r.choice(c['bgids'])
            o += [f"steps.{i}.outputs.v", f"steps.{i}.outcome == 'success'", f"always() && steps.{i}.outcome == 'failure'", f"always() && steps.{i}.conclusion == 'success'", f"failure() && steps.{i}.outputs.v == 'v-{i}'"] * 2
        if c.get('needs') and not c.get('comp'):
            n = self.r.choice(c['needs'])
            o += [f"needs.{n}.result == 'success'", f"always() && needs.{n}.result == 'failure'", f"needs.{n}.outputs.o == 'v-out'", f"needs.{n}.outputs.e"]
        if c.get('mx') and not c.get('comp'):
            k = self.r.choice(c['mx'])
            o += [f"matrix.{k} == '{self.ch('a', 'b', '1')}'", f"matrix.{k}"]
        if c.get('inputs') and c.get('bools'):
            i = self.r.choice(c['bools'])
            o += [f'inputs.{i}', f'!inputs.{i}', f'always() && inputs.{i}'] if not c.get('comp') else [f"inputs.{i} == 'true'"]
        e = self.r.choice(o)
        if e.startswith('!') or self.p(.25):
            e = x(e)
        return e

    # ---------- run steps ----------
    SHELLS = ['bash', 'sh', 'python', 'python3 {0}', 'bash -e {0}', 'bash --noprofile --norc -euo pipefail {0}', 'perl {0}', 'bash {0}', 'node {0}']

    def runbody(self, c, sid, shell, act, code):
        """act: list of writes"""
        tag = c.get('tag', '')
        key = tag + sid
        st = x('job.status')
        vals = '|'.join('$' + e for e in E)
        if shell in (None, 'bash', 'sh') or shell.startswith('bash'):
            L = [f'echo "DIFF::{key}=ran {st} {vals} n=$(echo "$PATH" | tr : "\\n" | grep -c pnp_)"']
            for a in act:
                if a[0] == 'out':
                    L.append(f'echo "{a[1]}={a[2]}" >> "$GITHUB_OUTPUT"')
                elif a[0] == 'outml':
                    L.append(f'printf \'%s<<EOX\\nl1\\nl2 {sid}\\nEOX\\n\' {a[1]} >> "$GITHUB_OUTPUT"')
                elif a[0] == 'env':
                    L.append(f'echo "{a[1]}={a[2]}" >> "$GITHUB_ENV"')
                elif a[0] == 'path':
                    L.append(f'echo "/tmp/pnp_{sid}" >> "$GITHUB_PATH"')
                elif a[0] == 'sum':
                    L.append('echo "# s" >> "$GITHUB_STEP_SUMMARY"')
                elif a[0] == 'ann':
                    L.append(f'echo "::{a[1]}::m-{sid}"')
                elif a[0] == 'false':
                    L += ['false', f'echo "DIFF::{key}.afterfalse=yes"']
                elif a[0] == 'pipe':
                    L += ['false | cat', f'echo "DIFF::{key}.afterpipe=yes"']
                elif a[0] == 'unset':
                    L += ['echo "$PN_NOPE"', f'echo "DIFF::{key}.afterunset=yes"']
            if code:
                L.append(f'exit {code}')
            return '\n'.join(L) + ('\n' if len(L) > 1 else '')
        if shell.startswith('python'):
            L = ['import os, sys', 'e = os.environ',
                 f"print('DIFF::{key}=ran {st} ' + '|'.join(e.get(k, '') for k in {E!r}), flush=True)"]
            for a in act:
                if a[0] in ('out', 'env'):
                    f = 'GITHUB_OUTPUT' if a[0] == 'out' else 'GITHUB_ENV'
                    L.append(f"open(e['{f}'], 'a').write('{a[1]}={a[2]}\\n')")
                elif a[0] == 'ann':
                    L.append(f"print('::{a[1]}::m-{sid}')")
            if code:
                L.append(f'sys.exit({code})')
            return '\n'.join(L) + '\n'
        if shell.startswith('perl'):
            L = [f'print "DIFF::{key}=ran {st} " . join("|", map {{ $ENV{{$_}} // "" }} qw({" ".join(E)})) . "\\n";']
            for a in act:
                if a[0] in ('out', 'env'):
                    f = 'GITHUB_OUTPUT' if a[0] == 'out' else 'GITHUB_ENV'
                    L.append(f'open(my $f{len(L)}, ">>", $ENV{{{f}}}); print {{$f{len(L)}}} "{a[1]}={a[2]}\\n"; close $f{len(L)};')
            if code:
                L.append(f'exit {code};')
            return '\n'.join(L) + '\n'
        L = ["const fs = require('fs'), e = process.env;", f"console.log('DIFF::{key}=ran {st} ' + {E!r}.map(k => e[k] || '').join('|'));"]
        for a in act:
            if a[0] in ('out', 'env'):
                f = 'GITHUB_OUTPUT' if a[0] == 'out' else 'GITHUB_ENV'
                L.append(f"fs.appendFileSync(e.{f}, '{a[1]}={a[2]}\\n');")
        if code:
            L.append(f'process.exit({code});')
        return '\n'.join(L) + '\n'

    def writes(self, c, sid):
        act = []
        if self.p(.6):
            act.append(('out', 'v', f'v-{sid}'))
        if self.p(.2):
            act.append(('outml', 'w'))
        if self.p(.3):
            act.append(('env', self.r.choice(E), self.ch(f'ge-{sid}', '', 'a', f'${{E1}}+{sid}' if False else 'b c')))
        if self.p(.15):
            act.append(('path',))
        if self.p(.1):
            act.append(('sum',))
        if self.p(.15):
            act.append(('ann', self.ch('warning', 'error', 'notice')))
        self.r.shuffle(act)
        return act

    def coe(self, c, q):
        if not self.p(q):
            return None
        o = [True, True, True, False, x('true'), x("github.event_name == 'push'"), x("env.E0 == 'a'"), x('failure()') if False else x('true')]
        if c.get('mx') and not c.get('comp'):
            o += [x(f"matrix.{self.r.choice(c['mx'])} == 'a'")]
        if c['ids']:
            o += [x(f"steps.{self.r.choice(c['ids'])}.outcome == 'success'")]
        if c.get('bools') and not c.get('comp'):
            o += [x(f"inputs.{self.r.choice(c['bools'])}")]
        return self.r.choice(o)

    def runstep(self, c, sid, comp=False):
        s = {}
        if self.p(.3):
            s['name'] = f'step {sid}' + (' ' + x('env.E1') if self.p(.3) else '') + (' ' + x(f"steps.{self.r.choice(c['ids'])}.outcome") if c['ids'] and self.p(.15) else '')
        s['id'] = sid
        if self.p(.5):
            s['if'] = self.stepif(c)
        sh = self.r.choice(self.SHELLS) if self.p(.4) else ('bash' if comp or self.p(.3) else None)
        if sh:
            s['shell'] = sh
        ce = self.coe(c, .35)
        if ce is not None:
            s['continue-on-error'] = ce
        if not comp and self.p(.1):
            s['timeout-minutes'] = self.ch(1, 5, x('fromJSON(\'3\')'))
        v = self.env(c, 'step', .3)
        if v:
            s['env'] = v
        if c.get('co') and self.p(.15):
            s['working-directory'] = self.ch('sub', './sub/deep', x("github.workspace"), 'sub/../sub')
        code = self.r.choice([1, 2, 3, 127, 255]) if self.p(.28 if not comp else .2) else 0
        act = self.writes(c, sid)
        bashy = sh is None or sh in ('bash', 'sh') or sh.startswith('bash')
        if bashy and self.p(.12):
            act.append((self.ch('false', 'pipe', 'unset'),))
        s['run'] = self.runbody(c, sid, sh, act, code)
        return s

    def special(self, c, sid, comp=False):
        """steps that end in an unusual way: expression errors, bad file commands, legacy and stop commands, signals, masks"""
        st, key = x('job.status'), c.get('tag', '') + sid
        ran = f'echo "DIFF::{key}=ran {st}"'
        k = self.ch('envexpr', 'ifexpr', 'runexpr', 'badenv', 'badout', 'legacy', 'stop', 'kill', 'wdir', 'mlenv', 'late', 'nested', 'hash', 'group', 'noaction',
                    'statein', 'blocked', 'withexpr', 'coeexpr', 'timeoutexpr', 'fmt', 'outjson', 'filter', 'sumfail', 'emptyrun')
        s = {'id': sid, 'shell': 'bash', 'run': ran + '\n'}
        if k == 'envexpr':
            s['env'] = {'E1': 'pre', 'E2': x("fromJSON(env.E0 || 'nojson')")}
        elif k == 'ifexpr':
            s['if'] = self.ch("fromJSON(steps.nope.outputs.x || '{')", "always() && fromJSON('nope')")
        elif k == 'runexpr':
            s['run'] = ran + f"\necho {x('fromJSON(steps.nope.outputs.x)')}\n"
        elif k == 'badenv':
            s['run'] = ran + f'\necho "E3=ok-{sid}" >> "$GITHUB_ENV"\necho "bad line" >> "$GITHUB_ENV"\necho "v=v-{sid}" >> "$GITHUB_OUTPUT"\n'
        elif k == 'badout':
            s['run'] = ran + f'\necho "v=v-{sid}" >> "$GITHUB_OUTPUT"\nprintf "w<<EOF\\nx\\n" >> "$GITHUB_OUTPUT"\necho "E3=o-{sid}" >> "$GITHUB_ENV"\n' + self.ch('', 'exit 4\n')
        elif k == 'legacy':
            s['run'] = ran + f'\necho "::set-output name=v::so-{sid}"\necho "::add-mask::pnmask{sid}"\necho "DIFF::{key}.mask=pnmask{sid}"\n' + self.ch('', f'echo "::set-env name=E1::x"\n')
        elif k == 'stop':
            s['run'] = ran + f'\necho "::stop-commands::tok{sid}"\necho "::error::hidden"\necho "::tok{sid}::"\necho "::warning::seen"\n'
        elif k == 'kill':
            s['run'] = ran + f'\necho "v=v-{sid}" >> "$GITHUB_OUTPUT"\nkill -{self.ch("KILL", "TERM", "HUP")} $$\nsleep 1\n'
        elif k == 'wdir':
            s['working-directory'] = self.ch('no/such', x("env.E2 && 'nope' || '.'"))
        elif k == 'mlenv':
            s['run'] = ran + f'\nprintf "E0<<Q\\nm1\\nm2 {sid}\\nQ\\nE1=after\\n" >> "$GITHUB_ENV"\n'
            s['env'] = {'E0': 'stepval'}
        elif k == 'late':
            s['run'] = ran + f'\nexit $(( {x("strategy.job-index")} + 0 ))\n'
        elif k == 'nested':
            s['run'] = ran + f"\necho \"DIFF::{key}.n={x('format(chr, env.E0, job.status, steps.s0.outcome)').replace('chr', chr(39) + '{0}-{1}-{2}' + chr(39))}\"\n"
        elif k == 'hash' and c.get('co'):
            s['if'] = "always() && hashFiles('sub/**') != ''"
            s['run'] = f"echo \"DIFF::{key}=ran {x(chr(39) + 'sub/a.txt' + chr(39)).replace('${{ ', '${{ hashFiles(').replace(' }}', ') }}')}\"\n"
        elif k == 'group':
            s['run'] = f'echo "::group::g"\n{ran}\necho "::endgroup::"\necho "::debug::d"\necho "::notice title=t,file=sub/a.txt,line=1::n"\n'
        elif k == 'noaction' and c.get('co') and not comp:
            s = {'id': sid, 'uses': './.github/actions/nope'}
        elif k == 'statein' and not comp:
            s['run'] = f'echo "DIFF::{key}=ran {x("toJSON(steps." + sid + ")")}|{x("steps.out.outputs.l")}"\n'.replace('l")}', 'l")}')
            s['run'] = f'echo "DIFF::{key}=ran {x("steps." + sid + ".outcome")}|{x("steps.out.outputs.v")}"\n'
        elif k == 'blocked':
            s['run'] = f'echo "DIFF::{key}=ran $GITHUB_JOB $CI $GITHUB_EVENT_NAME $RUNNER_OS"\necho "CI=no" >> "$GITHUB_ENV"\necho "GITHUB_JOB=x" >> "$GITHUB_ENV"\necho "RUNNER_OS=x" >> "$GITHUB_ENV"\n'
        elif k == 'withexpr' and c.get('co'):
            s = {'id': sid, 'uses': './.github/actions/' + self.ch('nm', 'np'), 'with': {'tag': key, 'late': x("fromJSON(env.E2 || 'z')")}}
        elif k == 'coeexpr':
            s['continue-on-error'] = x("fromJSON(env.E3 || 'false')")
            s['run'] += self.ch('', 'exit 9\n')
            s['env'] = {'E3': 'true'}
        elif k == 'timeoutexpr' and not comp:
            s['timeout-minutes'] = x("fromJSON(env.E2 || '1')")
        elif k == 'fmt':
            s['run'] = f"echo \"DIFF::{key}={x('contains(toJSON(steps.*.outcome), ' + chr(39) + 'failure' + chr(39) + ') && success() || job.status') if False else x('join(steps.*.outputs.v, ' + chr(39) + ',' + chr(39) + ')')}\"\n"
        elif k == 'outjson':
            s['run'] = ran + '\necho \'v={"k":[1,2,{"z":"é"}]}\' >> "$GITHUB_OUTPUT"\n'
        elif k == 'filter' and c.get('needs') and not comp:
            s['run'] = f"echo \"DIFF::{key}={x('join(needs.*.outputs.o, ' + chr(39) + ',' + chr(39) + ')')} {x('join(needs.*.result, ' + chr(39) + ',' + chr(39) + ')')}\"\n"
        elif k == 'sumfail':
            s['run'] = ran + '\necho "x" > "$GITHUB_STEP_SUMMARY"\nset -e\n[ -n "$PN_NOPE" ] && echo no\necho "DIFF::' + key + '.b=yes"\n'
        elif k == 'emptyrun':
            s['run'] = ':\n'
        if comp:
            for q in ('timeout-minutes',):
                s.pop(q, None)
        if self.p(.35) and 'if' not in s:
            s['if'] = self.stepif(c)
        if self.p(.35) and 'continue-on-error' not in s:
            s['continue-on-error'] = True
        if self.p(.25):
            s['name'] = f'sp {k}'
        return s

    def snap(self, c, k):
        tag = c.get('tag', '')
        s = {'name': f'snap{k}', 'if': 'always()', 'shell': 'bash',
             'env': {'PN_S': x('toJSON(steps)'), 'PN_E': '|'.join(x('env.' + e) for e in E), 'PN_X': x("format('{0}{1}{2}{3}', success(), failure(), cancelled(), always())") if False else x('job.status')},
             'run': f'echo "DIFF::{tag}snap{k}=$PN_X|$PN_E|{"|".join("$" + e for e in E)}|$(echo "$PATH" | tr : "\\n" | grep pnp_ | tr "\\n" ,)"\n'
                    f'echo "DIFF::{tag}steps{k}=$(printf %s "$PN_S" | tr -d "\\r\\n" | sed "s/  */ /g")"\n'}
        return s

    # ---------- background blocks ----------
    def bgblock(self, c, n):
        out = []
        kind = self.ch('wait', 'wait', 'waitall', 'parallel', 'parallel', 'cancel', 'implicit', 'inter', 'candone')
        ids = []

        def bg(i, par):
            sid = f'bg{n}{"abcd"[i]}'
            s = {'id': sid}
            if not par:
                s['background'] = True
            if self.p(.3):
                s['if'] = self.ch('always()', '!cancelled()', 'success()', 'failure()', "steps.nope.outcome == ''")
            if self.p(.3):
                s['continue-on-error'] = self.ch(True, x('true'))
            v = self.env(c, 'step', .3)
            if v:
                s['env'] = v
            if c.get('co') and self.p(.25):
                if self.p(.4):      # a composite action that writes no env or path (KNOWN pb8)
                    s['uses'] = self.ch('./', '$/') + '.github/actions/cq'
                    s['with'] = {'tag': sid, 'mode': self.ch('ok', 'soft', 'hard', 'nested')}
                    return s
                s['uses'] = self.ch('./', '$/') + '.github/actions/nm'     # KNOWN pb8 (composite), pb11 (posts): main-only node action
                s['with'] = {'tag': sid, 'fail': self.ch('', '', 'main')}
                return s
            sh = self.ch(None, None, 'bash', 'python', 'sh')
            if sh:
                s['shell'] = sh
            code = self.ch(0, 0, 0, 1, 7)
            act = [a for a in self.writes(c, sid) if a[0] not in ('path',)]
            # KNOWN pb7: members never write the same variable (wait lists are in step order anyway)
            act = [a if a[0] != 'env' else ('env', E[i], a[2]) for a in act]
            s['run'] = self.runbody(c, sid, sh, act, code)
            return s
        k = self.r.randint(1, 3)
        m = [bg(i, kind == 'parallel') for i in range(k)]
        ids = [s['id'] for s in m]
        if kind == 'parallel':
            out = [{'parallel': m}]
        elif kind == 'cancel':
            sid = f'bg{n}a'
            m = [{'id': sid, 'background': True, 'shell': 'bash', 'run': f'exec sleep 40'}]
            if self.p(.4):
                m[0]['continue-on-error'] = True
            out = m + [{'name': f'fg{n}', 'shell': 'bash', 'run': f'sleep 1; echo "DIFF::fg{n}=ran {x("job.status")}"'}, {'cancel': sid}]
            ids = [sid]
        elif kind == 'candone':
            m = [{'id': f'bg{n}a', 'background': True, 'shell': 'bash', 'run': self.runbody(c, f'bg{n}a', 'bash', [('out', 'v', 'cd'), ('env', 'E1', 'cd')], self.ch(0, 0, 5))}]
            if self.p(.5):
                m[0]['continue-on-error'] = True
            ids = [f'bg{n}a']
            out = m + [{'name': f'fg{n}', 'shell': 'bash', 'run': f'sleep 2; echo "DIFF::fg{n}=ran {x("job.status")}"'}, {'cancel': ids[0], 'name': f'stop {n}'}]
        elif kind == 'inter':
            while len(m) < 3:
                m.append(bg(len(m), False))
            ids = [s['id'] for s in m]
            out = [m[0], m[1], {'wait': ids[1]}, m[2], self.snap(c, f'{n}i'), {'wait': [ids[0], ids[2]]}]
        else:
            out = m
            for q in range(self.r.randint(0, 2)):
                f = {'name': f'fg{n}{q}', 'shell': 'bash', 'run': f'echo "DIFF::fg{n}{q}=ran {x("job.status")} {"|".join("$" + e for e in E)}"'}
                if self.p(.3):
                    f['if'] = 'always()'
                if self.p(.2):
                    f['run'] += '\nexit 1\n'
                    if self.p(.5):
                        f['continue-on-error'] = True
                out.append(f)
            if kind == 'wait':
                if self.p(.5) or k == 1:
                    w = {'wait': ids if k > 1 or self.p(.5) else ids[0]}
                    out.append(w)
                else:
                    for i in ids:
                        out.append({'wait': i})
                if self.p(.3):
                    out[-1]['name'] = f'join {n}'
            elif kind == 'waitall':
                out.append({'wait-all': True})
        if kind != 'implicit':
            c.setdefault('bgids', []).extend(ids)
        c['bg'] = True
        return out

    # ---------- action steps ----------
    def usestep(self, c, sid, comp=False):
        s = {}
        if self.p(.3):
            s['name'] = f'use {sid}' + (' ' + x('env.E2') if self.p(.3) else '')
        s['id'] = sid
        if self.p(.4):
            s['if'] = self.stepif(c)
        ce = self.coe(c, .3)
        if ce is not None:
            s['continue-on-error'] = ce
        v = self.env(c, 'step', .3)
        if v:
            s['env'] = v
        names = [n for n in self.comps if not comp or n > c['comp']]
        if names and self.p(.6):
            n = self.r.choice(names)
            if comp:
                s.pop('env', None)      # filed pn: the post of a nested action does not see this env on GitHub
            s['uses'] = ('./' if comp or self.p(.75) else '$/') + '.github/actions/' + n   # KNOWN pc8: no $/ in a composite action
            s['with'] = {'tag': (x('inputs.tag') + '-' if comp else c.get('tag', '')) + sid}
            if self.p(.4):
                s['with']['b0'] = self.ch(True, False, 'true', x("job.status == 'failure'"), x("env.E0 == 'a'"))
            if self.p(.5):
                s['with']['t0'] = self.envval(c, 'step') if not comp else self.ch(self.lit(), x('inputs.t0'), x('env.E0'))
        else:
            n = self.ch('nm', 'np', 'npf', 'nps', 'npp')
            pre = './'
            if not comp and n != 'npp' and self.p(.25):      # KNOWN pc7: no pre hook with $/
                pre = '$/'
            s['uses'] = pre + '.github/actions/' + n
            s['with'] = {'tag': (x('inputs.tag') + '-' if comp else c.get('tag', '')) + sid}
            if self.p(.35):
                s['with']['fail'] = self.ch('main', 'main', 'post', 'error') if n != 'nm' else 'main'
            if self.p(.3):
                s['with']['env'] = self.r.choice(E) + '=act-' + sid
            if self.p(.3):
                s['with']['late'] = x('job.status') if self.p(.5) or comp else x('env.' + self.r.choice(E))
        return s

    def body(self, c, n, comp=False, prefix='s'):
        out = []
        for k in range(n):
            sid = f'{prefix}{k}'
            q = self.r.random()
            if not comp and q < .13 and c.get('bgok'):
                out += self.bgblock(c, k)
                if self.p(.5):
                    out.append(self.snap(c, k))
                continue
            if q < .38 and c.get('co'):
                s = self.usestep(c, sid, comp)
            elif q < .6 and self.sp:
                s = self.special(c, sid, comp)
            else:
                s = self.runstep(c, sid, comp)
            if self.p(.12):
                s.pop('id')          # a step without id is not in the steps context
            else:
                c['ids'].append(sid)
            out.append(s)
            if self.p(.12):
                out.append(self.snap(c, k))
        return out

    def composite(self, name):
        # ids and inputs of a composite action
        c = {'comp': name, 'ids': [], 'inputs': ['t0', 'b0'], 'bools': ['b0'], 'co': True, 'tag': x('inputs.tag') + '.'}
        steps = self.body(c, self.r.randint(2, 5), True, 'i')
        if self.p(.6):
            steps.append(self.snap(c, 'z'))
        outs = {}
        if c['ids']:
            i, j = self.r.choice(c['ids']), self.r.choice(c['ids'])
            outs = {'v': {'value': x(f'steps.{i}.outputs.v')}, 'w': {'value': self.ch(x(f'steps.{j}.outcome'), 'lit', x('inputs.t0'), x(f"steps.{j}.outputs.w || 'none'"), x('job.status'))}}
        d = {'name': name, 'description': 'd', 'inputs': {'tag': {'required': True}, 't0': {'default': self.ch('dt', '', x('github.event_name'))},
             'b0': {'default': self.ch('true', 'false')}}, 'outputs': outs, 'runs': {'using': 'composite', 'steps': steps}}
        for o in outs.values():
            o['description'] = 'o'
        self.comps[name] = d
        self.files[f'.github/actions/{name}/action.yml'] = d

    # ---------- jobs ----------
    def jobif(self, c):
        o = ['always()', 'failure()', 'success()', '!cancelled()', 'false', "github.event_name == 'push'", "!failure()", 'cancelled()', "github.ref_type == 'tag'", '!success()']
        if c.get('needs'):
            n, m = self.r.choice(c['needs']), self.r.choice(c['needs'])
            o += [f"needs.{n}.result == 'success'", f"always() && needs.{n}.result == 'failure'", f"always() && needs.{n}.result != 'skipped'",
                  f"needs.{n}.outputs.o == 'v-out'", f"always() && needs.{n}.outputs.o != ''", f"failure() && needs.{n}.result == 'failure'",
                  "contains(needs.*.result, 'failure')", "always() && contains(needs.*.result, 'failure')", "!cancelled() && !contains(needs.*.result, 'failure')",
                  "always() && contains(join(needs.*.result, ','), 'skipped')", f"success() || needs.{m}.result == 'skipped'", f"always() && needs.{n}.outputs.st == 'failure'",
                  f"!failure() && !cancelled() && needs.{n}.result == 'success'"] * 2
            anc = set().union(*[self.anc.get(k, set()) for k in c['needs']])
            if not anc <= set(c['needs']):      # filed pn: `needs` of a job if: holds every ancestor on GitHub
                o = [e for e in o if 'needs.*' not in e]
        if c.get('bools'):
            i = self.r.choice(c['bools'])
            o += [f'inputs.{i}', f'!inputs.{i}', f'always() && inputs.{i}'] * 3
        e = self.r.choice(o)
        return x(e) if e.startswith('!') or self.p(.3) else e

    def matrix(self, c):
        m = {'a': ['a', 'b']}
        if self.p(.5):
            m['n'] = self.ch([1, 2], [1], ['1', 'x y'], [True, False], [1.5, 2])
        if self.p(.3) and c.get('needs'):
            n = self.r.choice(c['needs'])
            m['a'] = x(f"fromJSON(needs.{n}.outputs.l || '[\"a\", \"d\"]')")
        if self.p(.35):
            m['include'] = self.r.sample([{'a': 'a', 'z': 'za'}, {'a': 'c'}, {'z': 'all'}, {'a': 'b', 'n': 1, 'z': 'b1'}, {'n': 1, 'z': 'n1'}], self.r.randint(1, 2))
        if self.p(.25):
            m['exclude'] = [self.ch({'a': 'b'}, {'a': 'a', 'n': 1}, {'a': 'z'})] if 'n' in m else [{'a': 'b'}]
        if self.p(.15):
            m = x('fromJSON(\'{"include":[{"a":"a","n":1},{"a":"b"},{"a":"b","z":{"k":[1,2]}}]}\')')
        s = {'matrix': m}
        # the order of legs must not matter: no cancel of a running leg
        if self.p(.35):
            s['max-parallel'] = 1
            if self.p(.5):
                s['fail-fast'] = self.ch(True, x('true'))
        if 'fail-fast' not in s:
            if s.get('max-parallel') != 1 or self.p(.6):
                s['fail-fast'] = self.ch(False, x("github.event_name != 'push'"))
        if isinstance(m, str):
            return s, ['a', 'n']
        ks = ['a'] + (['n'] if 'n' in m else []) + (['z'] if 'include' in m and any('z' in i for i in m['include']) else [])
        return s, ks

    def ctxstep(self, c, jid):
        env = {'PN_N': x('toJSON(needs)')}
        run = f'echo "DIFF::needs=$(printf %s "$PN_N" | tr -d "\\r\\n" | sed "s/  */ /g")"\necho "DIFF::env0={"|".join("$" + e for e in E)}"\n'
        if c.get('mx'):
            env['PN_M'] = x('toJSON(matrix)')
            env['PN_T'] = x('toJSON(strategy)')
            run += 'echo "DIFF::mx=$(printf %s "$PN_M" | tr -d "\\r\\n") $(printf %s "$PN_T" | tr -d "\\r\\n")"\n'
        if c.get('inputs'):
            env['PN_I'] = x('toJSON(inputs)')
            run += 'echo "DIFF::in=$(printf %s "$PN_I" | tr -d "\\r\\n")"\n'
            if c.get('called'):
                env['PN_K'] = x("format('{0} {1}', secrets.tok == 'pn-dummy-value-1', secrets.TOK != '')")
                run += 'echo "DIFF::sec=$PN_K"\n'
        return {'name': 'ctx', 'if': 'always()', 'shell': 'bash', 'env': env, 'run': run}

    def job(self, jid, needs, w, called=None):
        c = {'needs': needs, 'ids': [], 'co': self.p(.75), 'bgok': True}
        if called:
            c.update(inputs=called['inputs'], bools=called['bools'], called=True)
        j = {}
        self.anc[jid] = set(needs).union(*[self.anc.get(k, set()) for k in needs])
        if needs:
            j['needs'] = needs if len(needs) > 1 or self.p(.5) else needs[0]
        if self.p(.35 if needs else .15):
            j['if'] = self.jobif(c)
        if (not called or not called.get('mcall')) and self.p(.33 if not called else .2):
            j['strategy'], c['mx'] = self.matrix(c)
        if self.p(.25) or called and c.get('mx'):      # KNOWN pg1: a called matrix job needs a name with its values
            j['name'] = f'J {jid}' + (' ' + x('matrix.a') + ' ' + x("matrix.n || 'non'") + ' ' + x('strategy.job-index') if c.get('mx') else self.ch('', ' ' + x('github.event_name'), ' (x)'))
        if self.p(.25):
            o = [True, True, False, x("github.event_name == 'push'")]
            if c.get('mx'):
                o += [x("matrix.a == 'a'")] * 2
            if needs:
                o += [x(f"needs.{needs[0]}.result == 'success'")]
            j['continue-on-error'] = self.r.choice(o)
        if self.p(.15):
            j['timeout-minutes'] = self.ch(5, x("github.event_name == 'push' && 6 || 7"))
        if self.p(.2):
            j['permissions'] = self.ch({'contents': 'read'}, 'read-all', {'contents': 'read', 'actions': 'read'}) if not called else {'contents': 'read'}
        if self.p(.12) and not called:
            j['cache-mode'] = self.ch('read', 'write', 'write-only', 'none')
        if self.p(.12):
            sh = getattr(self, 'shared', {})
            self.shared = sh
            g = f'pn-{w}-{jid}' + ('-' + x('github.workflow') + x('github.run_id') if called else '') if called or self.p(.3) or c.get('mx') or sh.get(w, 0) > 1 else f'pn-{w}-shared'
            if g.endswith('shared'):        # two jobs at most: a third pending job would cancel the second
                sh[w] = sh.get(w, 0) + 1
            if called:
                g += '-' + x('inputs.s0')
            if c.get('mx'):
                g += '-' + x('strategy.job-index')
            j['concurrency'] = g if self.p(.5) else {'group': g, 'cancel-in-progress': False}
        v = self.env(c, 'job', .45)
        if v:
            j['env'] = v
        if self.p(.25):
            j['defaults'] = {'run': {}}
            if self.p(.7):
                j['defaults']['run']['shell'] = self.ch('bash', 'sh', 'bash {0}')
            if self.p(.6) or not j['defaults']['run']:
                j['defaults']['run']['working-directory'] = self.ch('sub', './sub/deep') if c['co'] else '.'
        elif not c['co']:
            j['defaults'] = {'run': {'working-directory': '/tmp'}}
        j['runs-on'] = self.ch('ubuntu-latest', 'ubuntu-latest', ['ubuntu-latest'], x("'ubuntu-latest'"))
        steps = []
        if c['co']:
            steps.append({'uses': 'actions/checkout@v5'})
        steps.append(self.ctxstep(c, jid))
        steps += self.body(c, self.r.randint(3, 8))
        # outputs: same value in every leg
        outs = {}
        if c['ids']:
            i = self.r.choice(c['ids'])
            outs['o'] = self.ch(x(f'steps.{i}.outputs.v'), x('steps.out.outputs.v'), x('steps.out.outputs.v'))
            if c.get('bgids'):
                outs['b'] = x(f"steps.{self.r.choice(c['bgids'])}.outputs.v")
            if not c.get('mx'):
                outs['st'] = x(f'steps.{self.r.choice(c["ids"])}.outcome')
                outs['js'] = x('job.status')
                outs['e'] = x('env.' + self.r.choice(E))
                outs['z'] = self.ch(x("runner.os"), x("failure() && 1") if False else x("steps.out.conclusion"), x("needs.*.result[0]") if False else x("github.event_name"),
                                    x("env.E0 && env.E1 || 'none'"), x("fromJSON(steps.out.outputs.l || '[0]')[0]"), x("contains(steps.*.outcome, 'failure')"), x("strategy.job-total"))
        else:
            outs['o'] = x('steps.out.outputs.v')
        if c.get('mx'):
            if j['strategy'].get('max-parallel') == 1:
                outs['lv'] = self.ch(x('matrix.a'), x("matrix.a == 'a' && 'only-a' || ''"), x('strategy.job-index'), x('job.status'))
        outs['l'] = x('steps.out.outputs.l')
        s = {'id': 'out', 'shell': 'bash', 'run': 'echo "v=v-out" >> "$GITHUB_OUTPUT"\necho \'l=["a","b"]\' >> "$GITHUB_OUTPUT"\n'}
        if self.p(.7):
            s['if'] = self.ch('always()', '!cancelled()')
            if s['if'][0] == '!':
                s['if'] = x(s['if'])
        steps.insert(self.r.randint(1 + c['co'], len(steps)), s) if not c.get('bg') else steps.append(s)
        if self.p(.2) and not called:
            nm = f'art-{jid}' + ('-' + x('strategy.job-index') if c.get('mx') else '')
            steps += [{'name': 'mkart', 'if': 'always()', 'shell': 'bash', 'run': f'mkdir -p "$RUNNER_TEMP/a/d"; echo {jid} > "$RUNNER_TEMP/a/{jid}-{x("strategy.job-index")}.txt"; echo z > "$RUNNER_TEMP/a/d/z.txt"'},
                      {'id': 'up', 'if': self.ch('always()', 'success()', x('!cancelled()')), 'uses': 'actions/upload-artifact@v6', 'with': {'name': nm, 'path': x('runner.temp') + '/a'}}]
            self.arts.append(jid)
        have = [n for n in needs if n in self.arts]
        if have and not called:
            steps += [{'id': 'dl', 'continue-on-error': True, 'uses': 'actions/download-artifact@v7', 'with': {'pattern': f'art-{have[0]}*', 'merge-multiple': self.ch(True, False), 'path': x('runner.temp') + '/dl'}},
                      {'name': 'lsart', 'if': 'always()', 'shell': 'bash', 'run': 'echo "DIFF::dl=' + x('steps.dl.outcome') + ' $(cd "$RUNNER_TEMP" && find dl -type f 2>/dev/null | sort | tr "\\n" " ")"'}]
        steps.append(self.snap(c, 'end'))
        j['outputs'] = outs
        j['steps'] = steps
        return j

    def calljob(self, jid, needs, called=None, matrix_ok=True, names=None):
        n = self.r.choice(names or sorted(self.calls))
        d = self.calls[n]
        c = {'needs': needs, 'ids': []}
        if called:
            c.update(inputs=called['inputs'], bools=called['bools'])
        j = {}
        self.anc[jid] = set(needs).union(*[self.anc.get(k, set()) for k in needs])
        if needs:
            j['needs'] = needs
        if self.p(.35):
            j['if'] = self.jobif(c)
        if self.p(.2):
            j['name'] = f'C {jid}'
        mx = None
        if matrix_ok and d['leaf'] and n != '_l2.yml' and self.p(.35):
            j['strategy'] = {'fail-fast': False, 'matrix': {'a': ['a', 'b']}}
            if self.p(.3):
                j['strategy']['matrix']['include'] = [{'a': 'c', 'z': True}]
            mx = 'a'
            j.pop('name', None)
        j['uses'] = f'./.github/workflows/{n}'
        w = {'s0': self.ch('lit', x('github.event_name'), x('matrix.a') if mx else 'x', x(f'needs.{needs[0]}.outputs.o') if needs else 'y')}
        if self.p(.6):
            w['b0'] = self.ch(True, False, x("github.event_name == 'push'"), x(f"needs.{needs[0]}.result == 'success'") if needs else True, x("matrix.a == 'a'") if mx else False)
        if self.p(.4):
            w['n0'] = self.ch(0, 7, 1.5, x("fromJSON('3')"), x('strategy.job-index') if mx else 4)
        j['with'] = w
        j['secrets'] = self.ch('inherit', {'tok': 'pn-dummy-value-1'}, {'tok': 'pn-dummy-value-1'}, None)
        if j['secrets'] is None:
            del j['secrets']
        if self.p(.1) and not called:
            j['permissions'] = 'read-all'
        return j

    def callee(self, n, leaf):
        inp = {'s0': {'type': 'string', 'default': 'ds'}, 'b0': {'type': 'boolean', 'default': self.ch(True, False)}, 'n0': {'type': 'number', 'default': self.ch(1, 2.5)}}
        for k in inp:
            if self.p(.3) and k != 's0':
                del inp[k]['default']
        if self.p(.3):
            inp['s0'] = {'type': 'string', 'required': True}
        called = {'inputs': ['s0', 'b0', 'n0'], 'bools': ['b0']}
        jobs = {}
        called['mcall'] = leaf and n != '_l2.yml'      # _l2 may hold a matrix job, so no matrix caller calls it (ADR 0086)
        ids = []
        for k in range(self.r.randint(1, 2 if not leaf else 3)):
            jid = f'k{k}'
            needs = self.r.sample(ids, self.r.randint(1, len(ids))) if ids and self.p(.7) else []
            jobs[jid] = self.job(jid, needs, n[:3], called)
            if k == 0:
                jobs[jid].pop('if', None)      # filed pn: a call whose jobs are all skipped loses its literal outputs
            ids.append(jid)
        if not leaf:
            jid = 'kc'
            needs = self.r.sample(ids, 1) if self.p(.7) else []
            jobs[jid] = self.calljob(jid, needs, called, False, [m for m in self.calls if self.calls[m]['leaf']])
            ids.append(jid)
        last = self.r.choice([i for i in ids])
        d = {'name': 'called ' + n, 'on': {'workflow_call': {'inputs': inp, 'secrets': {'tok': {'required': False}},
             'outputs': {'o': {'value': x(f'jobs.{last}.outputs.o')}, 'st': {'value': x(f'jobs.{ids[0]}.result')}, 'l': {'value': '["a","b"]'},
                         'e': {'value': x(f"jobs.{ids[0]}.outputs.o || 'eo'")}}}}}
        v = self.env({}, 'wf', .4)
        if v:
            d['env'] = v
        if self.p(.4):
            d['defaults'] = {'run': {'shell': self.ch('bash', 'sh', 'bash {0}')}}
        d['jobs'] = jobs
        self.calls[n] = {'leaf': leaf}
        self.files['.github/workflows/' + n] = d

    def workflow(self, w):
        d = {'name': w, 'on': 'push'}
        if self.p(.1):
            d['run-name'] = 'rn ' + x('github.event_name')
        v = self.env({}, 'wf', .5)
        if v:
            d['env'] = v
        if self.p(.15):
            d['permissions'] = self.ch({'contents': 'read'}, 'read-all', {'contents': 'write'})
        if self.p(.1):
            d['defaults'] = {'run': {'shell': self.ch('bash', 'sh')}}
        if self.p(.12):
            d['concurrency'] = {'group': 'pn-wf-' + x('github.workflow') + '-' + x('github.ref'), 'cancel-in-progress': self.ch(True, False)}
        jobs, ids = {}, []
        self.arts = []
        for k in range(self.r.randint(3, 6)):
            jid = f'j{k}'
            needs = sorted(self.r.sample(ids, self.r.randint(1, min(3, len(ids))))) if ids and self.p(.72) else []
            if self.p(.25) and self.calls:
                j = self.calljob(jid, needs)
                if d.get('permissions') and 'permissions' in j:
                    del j['permissions']      # a called job must not ask for more than its caller gives
            else:
                j = self.job(jid, needs, w)
            jobs[jid] = j
            ids.append(jid)
        jobs['sum'] = {'needs': ids, 'if': 'always()', 'runs-on': 'ubuntu-latest', 'steps': [self.ctxstep({'needs': ids}, 'sum')]}
        if jobs['sum']['steps'][0]:
            pass
        d['jobs'] = jobs
        self.files[f'.github/workflows/{w}.yml'] = d


JS = r'''const fs = require('fs'), path = require('path'), e = process.env;
const inp = n => e['INPUT_' + n.toUpperCase()] || '';
const stage = path.basename(process.argv[1], '.js');
const tag = inp('tag');
const order = path.join(e.RUNNER_TEMP, 'pn_order');
const E = ['E0', 'E1', 'E2', 'E3'].map(k => e[k] || '').join('|');
const f = inp('fail');
if (stage === 'main') {
  console.log(`DIFF::${tag}.main=${inp('late')} ${E} st=${e.STATE_pre || ''}`);
  fs.appendFileSync(e.GITHUB_OUTPUT, `v=nv-${tag}\n`);
  fs.appendFileSync(e.GITHUB_STATE, `m=sm-${tag}\n`);
  if (inp('env')) fs.appendFileSync(e.GITHUB_ENV, inp('env') + '\n');
  if (f === 'main') process.exitCode = 1;
  if (f === 'error') { console.log('::error::boom ' + tag); process.exitCode = 1; }
} else if (stage === 'pre') {
  console.log(`DIFF::${tag}.pre=ran`);
  fs.appendFileSync(e.GITHUB_STATE, 'pre=yes\n');
} else {
  fs.appendFileSync(order, tag + ',');
  console.log(`DIFF::${tag}.post=${inp('late')} ${E} st=${e.STATE_m || ''} order=${fs.readFileSync(order, 'utf8')}`);
  if (f === 'post') process.exitCode = 1;
}
'''


def node_actions(files):
    inp = {'tag': {'required': True}, 'fail': {'default': ''}, 'env': {'default': ''}, 'late': {'default': 'nolate'}}
    for n, extra in (('nm', {}), ('np', {'post': 'post.js'}), ('npf', {'post': 'post.js', 'post-if': 'failure()'}),
                     ('nps', {'post': 'post.js', 'post-if': 'success()'}), ('npp', {'pre': 'pre.js', 'post': 'post.js', 'post-if': 'always()'})):
        files[f'.github/actions/{n}/action.yml'] = {'name': n, 'description': 'd', 'inputs': inp, 'outputs': {'v': {'description': 'o'}},
                                                   'runs': dict({'using': 'node24', 'main': 'main.js'}, **extra)}
        for s in ('main', 'post', 'pre'):
            files[f'.github/actions/{n}/{s}.js'] = JS


CQ = {'name': 'cq', 'description': 'd', 'inputs': {'tag': {'required': True}, 'mode': {'default': 'ok'}},
      'outputs': {'v': {'description': 'o', 'value': x('steps.a.outputs.v')}, 'w': {'description': 'o', 'value': x('steps.b.outcome')}},
      'runs': {'using': 'composite', 'steps': [
          {'id': 'a', 'shell': 'bash', 'run': 'echo "DIFF::' + x('inputs.tag') + '.a=ran $E0|$E1"\necho "v=cq" >> "$GITHUB_OUTPUT"\n'},
          {'id': 'b', 'if': "inputs.mode != 'ok'", 'continue-on-error': x("inputs.mode == 'soft'"), 'shell': 'bash', 'run': 'echo "DIFF::' + x('inputs.tag') + '.b=ran"\nexit 6\n'},
          {'id': 'n', 'if': "always() && inputs.mode == 'nested'", 'uses': './.github/actions/nm', 'with': {'tag': x('inputs.tag') + '-n', 'late': x('job.status')}},
          {'if': "failure()", 'shell': 'bash', 'run': 'echo "DIFF::' + x('inputs.tag') + '.f=' + x('steps.b.outcome') + ' ' + x('steps.n.outcome') + '"'}]}}


def dump(d):
    if isinstance(d, str):
        return d
    t = yaml.safe_dump(d, sort_keys=False, width=10000, allow_unicode=True)
    return t.replace("\n'on':", '\non:').replace("wait-all: true", "wait-all:") if False else t.replace("\n'on':", '\non:')


def write(fx, files):
    d = os.path.join(ROOT, 'fixtures', fx)
    shutil.rmtree(d, ignore_errors=True)
    for p, v in files.items():
        q = os.path.join(d, p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'w', encoding='utf-8').write(dump(v))
    for p in ('sub/a.txt', 'sub/deep/b.txt'):
        q = os.path.join(d, p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'w').write('x\n')


if __name__ == '__main__':
    fx, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 30
    g = Gen(seed)
    node_actions(g.files)
    g.files['.github/actions/cq/action.yml'] = CQ
    for k in reversed(range(6)):
        g.composite(f'c{k}')
    for k in range(3):
        g.callee(f'_l{k}.yml', True)
    g.callee('_n0.yml', False)
    for k in range(n):
        g.workflow(f'w{k:02d}')
    write(fx, g.files)
    print(fx, 'jobs', sum(len(v['jobs']) for k, v in g.files.items() if isinstance(v, dict) and 'jobs' in v and '/w' in k))
